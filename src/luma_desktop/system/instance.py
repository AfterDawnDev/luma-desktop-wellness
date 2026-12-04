"""One application process with a local reopen signal."""

from hashlib import sha256
import os
from pathlib import Path
from time import monotonic, sleep

from PySide6.QtCore import QObject, QLockFile, Signal
from PySide6.QtNetwork import QLocalServer, QLocalSocket

from luma_desktop import APP_ID


class SingleInstance(QObject):
    activation_requested = Signal()

    def __init__(self, lock_path: Path) -> None:
        super().__init__()
        identity = os.path.normcase(str(lock_path.resolve()))
        self._endpoint = f"{APP_ID}.{sha256(identity.encode('utf-8')).hexdigest()[:24]}"
        self._lock = QLockFile(str(lock_path))
        self._lock.setStaleLockTime(0)
        self._server = QLocalServer(self)
        self._server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
        self._server.newConnection.connect(self._activate)

    def start(self) -> bool:
        """Return True to run, or False when the existing process reopens."""
        deadline = monotonic() + 3
        while True:
            if self._lock.tryLock(0):
                QLocalServer.removeServer(self._endpoint)
                if not self._server.listen(self._endpoint):
                    self._lock.unlock()
                    raise OSError(f"无法建立 Luma 本地连接：{self._server.errorString()}")
                return True
            if self._lock.error() != QLockFile.LockError.LockFailedError:
                raise OSError("无法锁定 Luma 实例，请检查本地数据目录的权限。")
            if self._notify_running():
                return False
            if monotonic() >= deadline:
                raise OSError("正在运行的 Luma 未响应，请先在托盘检查程序状态。")
            sleep(0.05)

    def _notify_running(self) -> bool:
        socket = QLocalSocket()
        socket.connectToServer(self._endpoint)
        if not socket.waitForConnected(200):
            return False
        if not socket.bytesAvailable():
            socket.waitForReadyRead(500)
        return bytes(socket.readAll()) == b"ok"

    def _activate(self) -> None:
        while self._server.hasPendingConnections():
            client = self._server.nextPendingConnection()
            client.disconnected.connect(client.deleteLater)
            self.activation_requested.emit()
            client.write(b"ok")
            client.disconnectFromServer()

    def close(self) -> None:
        self._server.close()
        if self._lock.isLocked():
            self._lock.unlock()
