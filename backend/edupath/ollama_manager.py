import atexit
import os
import shutil
import signal
import subprocess
import sys
import time
from django.conf import settings
from django.utils.log import getLogger

logger = getLogger(__name__)

class OllamaManager:
    process = None
    started = False

    @classmethod
    def is_available(cls):
        return shutil.which('ollama') is not None

    @classmethod
    def start(cls):
        if cls.started or not settings.OLLAMA_MANAGED:
            return

        if not cls.is_available():
            logger.warning('OLLAMA_MANAGED is enabled but the ollama CLI was not found on PATH.')
            return

        model = getattr(settings, 'OLLAMA_MODEL', 'llama3')
        port = getattr(settings, 'OLLAMA_PORT', 11434)
        host = getattr(settings, 'OLLAMA_HOST', 'localhost')
        api_url = getattr(settings, 'OLLAMA_URL', f'http://{host}:{port}/api/generate')

        logger.info('Starting Ollama server for AI service...')
        command = ['ollama', 'serve', '--port', str(port)]
        try:
            cls.process = subprocess.Popen(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                env=os.environ.copy(),
            )
        except Exception as exc:
            logger.error('Failed to launch Ollama server: %s', exc)
            cls.process = None
            return

        deadline = time.time() + 20
        while time.time() < deadline:
            if cls.process.poll() is not None:
                stderr = cls.process.stderr.read() if cls.process and cls.process.stderr else ''
                logger.error('Ollama server exited prematurely. stderr=%s', stderr)
                cls.process = None
                return
            if cls._is_ollama_ready(host, port):
                break
            time.sleep(0.5)

        if cls.process is None:
            return

        logger.info('Preloading Ollama model "%s"...', model)
        cls._pull_model(model)
        cls.started = True
        atexit.register(cls.stop)
        cls._register_signal_handlers()
        logger.info('Ollama server started and model preloaded at %s', api_url)

    @classmethod
    def stop(cls):
        if not cls.started or cls.process is None:
            return

        logger.info('Stopping Ollama server...')
        try:
            cls.process.terminate()
            cls.process.wait(timeout=10)
        except Exception:
            if cls.process and cls.process.poll() is None:
                cls.process.kill()
                cls.process.wait(timeout=5)
        finally:
            cls.process = None
            cls.started = False
            logger.info('Ollama server stopped.')

    @classmethod
    def _pull_model(cls, model):
        try:
            result = subprocess.run(
                ['ollama', 'pull', model],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                env=os.environ.copy(),
                timeout=120,
            )
            if result.returncode != 0:
                logger.error('Failed to preload Ollama model "%s": %s', model, result.stderr.strip())
            else:
                logger.info('Ollama model "%s" preloaded successfully.', model)
        except subprocess.TimeoutExpired:
            logger.warning('Timed out while preloading Ollama model "%s".', model)
        except Exception as exc:
            logger.error('Unexpected error while preloading Ollama model "%s": %s', model, exc)

    @classmethod
    def _is_ollama_ready(cls, host, port):
        import socket

        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(1.0)
            try:
                sock.connect((host, port))
                return True
            except Exception:
                return False

    @classmethod
    def _register_signal_handlers(cls):
        def _shutdown_handler(signum, frame):
            cls.stop()
            sys.exit(0)

        for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGQUIT):
            try:
                signal.signal(sig, _shutdown_handler)
            except Exception:
                pass
