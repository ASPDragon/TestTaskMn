import logging

from django.apps import AppConfig


class OrderQueueConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'order_queue'


logger = logging.getLogger(__name__)


class YourAppConfig(AppConfig):  # Replace 'YourApp' with your actual app name
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'your_app_name'  # Replace with your actual app name

    def ready(self):
        """Initialize NATS client when Django starts"""
        try:
            from .nats_client import get_nats_client

            # Initialize the NATS client
            client = get_nats_client()
            logger.info("NATS client initialized successfully")

        except Exception as e:
            logger.error(f"Failed to initialize NATS client: {e}")