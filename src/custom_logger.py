import logging
import os

def setup_logger(gui_text_widget=None):
    logger = logging.getLogger("FBMacro")
    logger.setLevel(logging.INFO)
    logger.handlers = []  # Clear existing handlers to prevent duplicate logging

    # 1. File Logger
    os.makedirs("logs", exist_ok=True)
    file_handler = logging.FileHandler("logs/app.log", encoding="utf-8")
    file_formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
    file_handler.setFormatter(file_formatter)
    logger.addHandler(file_handler)

    # 2. GUI Stream Logger
    if gui_text_widget:
        class TextWidgetHandler(logging.Handler):
            def __init__(self, widget):
                super().__init__()
                self.widget = widget

            def emit(self, record):
                msg = self.format(record)
                self.widget.configure(state="normal")
                self.widget.insert("end", msg + "\n")
                self.widget.see("end")  # Auto-scroll to the newest log entry
                self.widget.configure(state="disabled")

        gui_handler = TextWidgetHandler(gui_text_widget)
        gui_handler.setFormatter(logging.Formatter('%(asctime)s: %(message)s', datefmt='%H:%M:%S'))
        logger.addHandler(gui_handler)

    return logger