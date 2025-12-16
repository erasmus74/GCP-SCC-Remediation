"""Pub/Sub client for receiving SCC findings."""
import json
import logging
from typing import Callable, Dict, Any
from google.cloud import pubsub_v1
from google.api_core import retry

logger = logging.getLogger(__name__)


class PubSubClient:
    """Client for pulling messages from GCP Pub/Sub."""
    
    def __init__(self, project_id: str, subscription_id: str):
        self.project_id = project_id
        self.subscription_id = subscription_id
        self.subscriber = pubsub_v1.SubscriberClient()
        self.subscription_path = self.subscriber.subscription_path(
            project_id, subscription_id
        )
        
    def create_subscription_if_not_exists(self, topic_id: str):
        """Create subscription if it doesn't exist."""
        from google.api_core.exceptions import AlreadyExists
        
        publisher = pubsub_v1.PublisherClient()
        topic_path = publisher.topic_path(self.project_id, topic_id)
        
        try:
            self.subscriber.create_subscription(
                request={
                    "name": self.subscription_path,
                    "topic": topic_path,
                }
            )
            logger.info(f"Created subscription: {self.subscription_path}")
        except AlreadyExists:
            logger.info(f"Subscription already exists: {self.subscription_path}")
            
    def pull_messages(self, max_messages: int = 10, callback: Callable[[Dict[str, Any]], None] = None):
        """
        Pull messages from the subscription.
        
        Args:
            max_messages: Maximum number of messages to pull
            callback: Function to call for each message
        """
        response = self.subscriber.pull(
            request={
                "subscription": self.subscription_path,
                "max_messages": max_messages,
            },
            retry=retry.Retry(deadline=300),
        )
        
        ack_ids = []
        
        for received_message in response.received_messages:
            try:
                # Parse the message data
                message_data = json.loads(received_message.message.data.decode("utf-8"))
                
                logger.info(f"Received message: {received_message.message.message_id}")
                
                # Call the callback if provided
                if callback:
                    callback(message_data)
                    
                # Add to ack list
                ack_ids.append(received_message.ack_id)
                
            except Exception as e:
                logger.error(f"Error processing message: {e}")
                # Still acknowledge to avoid redelivery of bad messages
                ack_ids.append(received_message.ack_id)
                
        # Acknowledge all messages
        if ack_ids:
            self.subscriber.acknowledge(
                request={
                    "subscription": self.subscription_path,
                    "ack_ids": ack_ids,
                }
            )
            logger.info(f"Acknowledged {len(ack_ids)} messages")
            
        return len(response.received_messages)
        
    def listen(self, callback: Callable[[Dict[str, Any]], None]):
        """
        Start listening for messages (streaming pull).
        
        Args:
            callback: Function to call for each message
        """
        def message_callback(message):
            try:
                message_data = json.loads(message.data.decode("utf-8"))
                logger.info(f"Received streaming message: {message.message_id}")
                callback(message_data)
                message.ack()
            except Exception as e:
                logger.error(f"Error processing streaming message: {e}")
                message.nack()
                
        streaming_pull_future = self.subscriber.subscribe(
            self.subscription_path, callback=message_callback
        )
        
        logger.info(f"Listening for messages on {self.subscription_path}...")
        
        try:
            streaming_pull_future.result()
        except KeyboardInterrupt:
            streaming_pull_future.cancel()
            logger.info("Stopped listening for messages")
