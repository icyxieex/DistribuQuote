from kafka import KafkaConsumer as kafkaConsumerPy
from globalVar import LOGGER
from db.clickhousConn import ClickHouseConn

class KafkaConsumer:
    def __init__(self, bootstrap_servers:list[str], group_id: str = 'my_consumer_group', auto_offset_reset: str = 'earliest'):
        self.consumer = kafkaConsumerPy(
            bootstrap_servers=bootstrap_servers,
            group_id=group_id,
            auto_offset_reset=auto_offset_reset,
        )

    def consume(self, topic:str):
        self.consumer.subscribe([topic])
        for message in self.consumer:
            yield message 

    def close(self):
        self.consumer.close()

class BatchKafkaConsumer(KafkaConsumer):
    def __init__(self, 
                 bootstrap_servers: list[str], 
                 batch_size: int = 100,
                 group_id: str = 'batch_consumer_group', 
                 auto_offset_reset: str = 'earliest'):
        super().__init__(bootstrap_servers, group_id, auto_offset_reset)
        self.batch_size = batch_size
        self.message_batch = [] 

    def _transform_message(self, kafka_message_value: bytes) -> dict | None:
        raise NotImplementedError("Subclasses must implement this method")

    def _write_batch_to_database(self):
        raise NotImplementedError("Subclasses must implement this method")


    def process_messages(self, topic: str):
        self.consumer.subscribe([topic])
        LOGGER.info(f"BatchKafkaConsumer started processing messages from topic: {topic}")
        try:
            for message in self.consumer: # message is a KafkaMessage object from kafka-python
                print(message)
                transformed_msg = self._transform_message(message.value)
                if transformed_msg:
                    self.message_batch.append(transformed_msg)
                
                if len(self.message_batch) >= self.batch_size:
                    self._write_batch_to_database()
        except KeyboardInterrupt:
            LOGGER.info("Consumer interrupted by user. Flushing remaining messages...")
        except Exception as e:
            LOGGER.error(f"An unexpected error occurred in process_messages: {e}")
        finally:
            LOGGER.info("Flushing any remaining messages before exiting process_messages loop...")
            self._write_batch_to_database()
            LOGGER.info("BatchKafkaConsumer finished processing messages for this call.")

    def close(self):
        LOGGER.info("Closing BatchKafkaConsumer. Flushing any final messages...")
        self._write_batch_to_database() 
        super().close()

class QuoteKafkaConsumer(BatchKafkaConsumer):
    def __init__(self, 
                 bootstrap_servers: list[str], 
                 batch_size: int = 100,
                 group_id: str = 'quote_consumer_group', 
                 auto_offset_reset: str = 'earliest',
                 clickhouse_conn: ClickHouseConn = None
                 ):
        super().__init__(bootstrap_servers, batch_size, group_id, auto_offset_reset)
        self.clickhouse_conn = clickhouse_conn

    def _transform_message(self, kafka_message_value: bytes) -> dict | None:
        return kafka_message_value.decode('utf-8')
    
