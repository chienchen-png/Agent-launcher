from __future__ import annotations

import json
import threading
import urllib.request
import urllib.error

from PySide6.QtCore import QObject, QRunnable, Signal, Slot

from core.env_checker import EnvChecker, CheckResult
from core.installer import install_python_msix, install_vscode, install_vscode_with_progress


class WorkerSignals(QObject):
    results = Signal(list)
    error = Signal(str)
    done = Signal()


class ApiTestSignals(QObject):
    """专用于 API 连通性测试的信号。"""
    success = Signal(str)   # 成功时携带模型名
    failure = Signal(str)   # 失败时携带错误描述
    done = Signal()


class InstallSignals(QObject):
    """专用于安装任务进度和取消的信号。"""
    progress = Signal(int, str)  # (percent: int, message: str)
    done = Signal()
    error = Signal(str)
    cancelled = Signal()


class EnvCheckTask(QRunnable):
    def __init__(self, checker: EnvChecker) -> None:
        super().__init__()
        self.checker = checker
        self.signals = WorkerSignals()

    @Slot()
    def run(self) -> None:
        try:
            self.signals.results.emit(self.checker.check_all())
        except Exception as exc:
            self.signals.error.emit(str(exc))
        finally:
            self.signals.done.emit()


class InstallTask(QRunnable):
    def __init__(self, kind: str, install_path: str = "", create_shortcut: bool = True) -> None:
        super().__init__()
        self.kind = kind
        self.install_path = install_path
        self.create_shortcut = create_shortcut
        self.signals = InstallSignals()
        self._cancel_event = threading.Event()

    def cancel(self) -> None:
        self._cancel_event.set()

    @Slot()
    def run(self) -> None:
        try:
            if self.kind == "vscode":
                install_vscode_with_progress(
                    self.install_path,
                    self.create_shortcut,
                    progress_callback=lambda pct, msg: self.signals.progress.emit(pct, msg),
                    cancel_event=self._cancel_event,
                )
            elif self.kind == "python":
                install_python_msix(self.create_shortcut)
                self.signals.progress.emit(100, "安装完成")
            else:
                raise RuntimeError("未知安装任务。")
        except Exception as exc:
            if self._cancel_event.is_set():
                self.signals.cancelled.emit()
            else:
                self.signals.error.emit(str(exc))
        finally:
            self.signals.done.emit()


class ApiTestTask(QRunnable):
    """后台任务：向 AI API 发送一条最简消息，验证连通性。

    使用 OpenAI 兼容的 /chat/completions 端点。
    """

    TIMEOUT_SEC = 10

    def __init__(self, base_url: str, api_key: str, model: str) -> None:
        super().__init__()
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key
        self._model = model
        self.signals = ApiTestSignals()

    @Slot()
    def run(self) -> None:
        try:
            self._do_test()
        except Exception as exc:
            self.signals.failure.emit(str(exc))
        finally:
            self.signals.done.emit()

    def _do_test(self) -> None:
        url = f"{self._base_url}/chat/completions"
        payload = json.dumps({
            "model": self._model,
            "messages": [{"role": "user", "content": "Hi"}],
            "max_tokens": 1,
        }).encode("utf-8")

        req = urllib.request.Request(
            url,
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self._api_key}",
            },
            method="POST",
        )

        try:
            with urllib.request.urlopen(req, timeout=self.TIMEOUT_SEC) as resp:
                body = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = ""
            try:
                detail = json.loads(exc.read().decode("utf-8"))
                detail = detail.get("error", {}).get("message", exc.reason)
            except Exception:
                detail = exc.reason
            self.signals.failure.emit(f"HTTP {exc.code}: {detail}")
            return
        except urllib.error.URLError as exc:
            self.signals.failure.emit(f"无法连接：{exc.reason}")
            return
        except Exception as exc:
            self.signals.failure.emit(f"请求异常：{exc}")
            return

        # 检查响应中是否包含有效的 choices
        choices = body.get("choices")
        if not choices or not isinstance(choices, list):
            self.signals.failure.emit("响应格式异常：未返回 choices")
            return

        content = choices[0].get("message", {}).get("content", "")
        self.signals.success.emit(f"测试通过 — 模型 {self._model} 正常响应")

