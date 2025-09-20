import logging
import logging.handlers
import os


def setup_logging():
    log_dir = "logs"
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)

    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)

    root_logger.handlers.clear()

    formatter = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s", datefmt="%Y-%m-%d %H:%M:%S")

    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)

    file_handler = logging.handlers.RotatingFileHandler(
        filename=f"{log_dir}/email_agent.log",
        maxBytes=10 * 1024 * 1024,  # 10MB
        backupCount=5,
    )
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(formatter)
    root_logger.addHandler(file_handler)

    error_handler = logging.handlers.RotatingFileHandler(
        filename=f"{log_dir}/email_agent_errors.log",
        maxBytes=10 * 1024 * 1024,  # 10MB
        backupCount=5,
    )
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(formatter)
    root_logger.addHandler(error_handler)

    email_monitor_logger = logging.getLogger("email_monitor")
    email_monitor_handler = logging.handlers.RotatingFileHandler(
        filename=f"{log_dir}/email_monitor.log",
        maxBytes=10 * 1024 * 1024,  # 10MB
        backupCount=5,
    )
    email_monitor_handler.setLevel(logging.INFO)
    email_monitor_handler.setFormatter(formatter)
    email_monitor_logger.addHandler(email_monitor_handler)

    gmail_logger = logging.getLogger("gmail_service")
    gmail_handler = logging.handlers.RotatingFileHandler(
        filename=f"{log_dir}/gmail_service.log", maxBytes=10 * 1024 * 1024, backupCount=5
    )
    gmail_handler.setLevel(logging.INFO)
    gmail_handler.setFormatter(formatter)
    gmail_logger.addHandler(gmail_handler)

    ai_logger = logging.getLogger("ai_agents")
    ai_handler = logging.handlers.RotatingFileHandler(
        filename=f"{log_dir}/ai_agents.log", maxBytes=10 * 1024 * 1024, backupCount=5
    )
    ai_handler.setLevel(logging.INFO)
    ai_handler.setFormatter(formatter)
    ai_logger.addHandler(ai_handler)

    logging.getLogger("uvicorn").setLevel(logging.INFO)
    logging.getLogger("sqlalchemy").setLevel(logging.WARNING)
    logging.getLogger("google").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("requests").setLevel(logging.WARNING)

    logging.info("Logging configuration completed")


def get_logger(name: str):
    return logging.getLogger(name)


class LoggerMixin:
    @property
    def logger(self):
        if not hasattr(self, "_logger"):
            self._logger = logging.getLogger(self.__class__.__module__ + "." + self.__class__.__name__)
        return self._logger
