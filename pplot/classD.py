import sys
import time
import threading

class Spinner:
    def __init__(self):
        self._stop_event = threading.Event()
        self.progress = 0
        self.max = 100
        self.thread = None

    def start(self, progress, max_value):
        self.progress = progress
        self.max = max_value
        self._stop_event.clear()
        self.thread = threading.Thread(target=self._spin)
        self.thread.start()

    def _spin(self):
        # chars = ['/', '-', '\\', '|']
        chars = ['⠋','⠙','⠹','⠸','⠼','⠴','⠦','⠧','⠇','⠏']
        idx = 0
        while not self._stop_event.is_set():
            sys.stdout.write(f'\r{chars[idx % len(chars)]} {self.progress}/{self.max}')
            sys.stdout.flush()
            time.sleep(0.1)
            idx += 1

    def update(self, progress=1):
        if progress==1:
            self.progress+=1
        else:
            self.progress = progress

    def stop(self):
        self._stop_event.set()
        if self.thread:
            self.thread.join()
        sys.stdout.write("\r")
        sys.stdout.flush()
