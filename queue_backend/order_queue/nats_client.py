# nats_client.py
import asyncio
import json
import threading
from typing import Union, Dict, Any
import atexit

from django.conf import settings
from nats.aio.client import Client as NATS


class DjangoNATSClient:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        self.nc = NATS()
        self.loop = None
        self.thread = None
        self.is_ready = threading.Event()
        self.nats_url = getattr(settings, 'NATS_URL', 'nats://127.0.0.1:4222')

        self._setup_event_loop()
        self._initialized = True
        atexit.register(self.close)

    def _setup_event_loop(self):
        def run_loop():
            try:
                self.loop = asyncio.new_event_loop()
                asyncio.set_event_loop(self.loop)
                self.is_ready.set()
                self.loop.run_forever()
            except Exception:
                pass

        self.thread = threading.Thread(target=run_loop, daemon=True, name="NATS-EventLoop")
        self.thread.start()
        self.is_ready.wait(timeout=5.0)

    async def _connect_if_needed(self):
        if not self.nc.is_connected:
            await self.nc.connect(self.nats_url)

    def send_to_terminal(self, message: Union[Dict[Any, Any], str], terminal_id: str = "default") -> bool:
        """
        Send a message to a specific terminal via NATS

        Args:
            message: Message to send to terminal
            terminal_id: Terminal identifier (default: "default")

        Returns:
            bool: True if successful, False otherwise
        """
        return self._publish_message(f"terminal.{terminal_id}", message)

    def send_notification(self, message: Union[Dict[Any, Any], str]) -> bool:
        """
        Send a notification message to all listening terminals

        Args:
            message: Notification message

        Returns:
            bool: True if successful, False otherwise
        """
        return self._publish_message("terminal.notifications", message)

    def send_command_result(self, command: str, result: Any, terminal_id: str = "default") -> bool:
        """
        Send command execution result to terminal

        Args:
            command: The command that was executed
            result: Result of the command
            terminal_id: Terminal identifier

        Returns:
            bool: True if successful, False otherwise
        """
        payload = {
            "type": "command_result",
            "command": command,
            "result": result,
            "timestamp": self._get_timestamp()
        }
        return self._publish_message(f"terminal.{terminal_id}.results", payload)

    def _publish_message(self, subject: str, message: Union[Dict[Any, Any], str]) -> bool:
        """Internal method to publish messages via NATS"""
        if not self.is_ready.is_set():
            return False

        async def _publish():
            try:
                await self._connect_if_needed()

                if isinstance(message, dict):
                    msg_str = json.dumps(message, default=str)
                else:
                    msg_str = str(message)

                await self.nc.publish(subject, msg_str.encode('utf-8'))
                return True

            except Exception:
                return False

        try:
            future = asyncio.run_coroutine_threadsafe(_publish(), self.loop)
            return future.result(timeout=5.0)
        except Exception:
            return False

    def _get_timestamp(self):
        """Get current timestamp"""
        from datetime import datetime
        return datetime.now().isoformat()

    def close(self):
        if not hasattr(self, '_initialized') or not self._initialized:
            return

        async def _close():
            try:
                if self.nc and self.nc.is_connected:
                    await self.nc.close()
            except Exception:
                pass

        try:
            if self.loop and not self.loop.is_closed():
                future = asyncio.run_coroutine_threadsafe(_close(), self.loop)
                future.result(timeout=2.0)
                self.loop.call_soon_threadsafe(self.loop.stop)
        except Exception:
            pass


# Global instance
_nats_client = None


def get_nats_client() -> DjangoNATSClient:
    global _nats_client
    if _nats_client is None:
        _nats_client = DjangoNATSClient()
    return _nats_client


# Convenience functions for sending messages to terminals
def send_to_terminal(message: Union[Dict[Any, Any], str], terminal_id: str = "default") -> bool:
    """Send a message to a specific terminal"""
    return get_nats_client().send_to_terminal(message, terminal_id)


def send_notification(message: Union[Dict[Any, Any], str]) -> bool:
    """Send a notification to all terminals"""
    return get_nats_client().send_notification(message)


def send_command_result(command: str, result: Any, terminal_id: str = "default") -> bool:
    """Send command result to terminal"""
    return get_nats_client().send_command_result(command, result, terminal_id)


# Backward compatibility - maps to terminal messages
def publish_message(subject: str, message: Union[Dict[Any, Any], str]) -> bool:
    """
    Publish message to terminal via NATS subject

    Args:
        subject: NATS subject (will be prefixed with 'terminal.' if not already)
        message: Message to send

    Returns:
        bool: Success status
    """
    # Ensure subject is terminal-related
    if not subject.startswith('terminal.'):
        subject = f'terminal.{subject}'

    return get_nats_client()._publish_message(subject, message)