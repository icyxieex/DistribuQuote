# from customKafka.consumer import QuoteKafkaConsumer
# from kafka import KafkaProducer
# from globalVar import CONFIG

# def main():
#     producer = KafkaProducer(bootstrap_servers=CONFIG.get_value('kafka_servers'))
#     producer.send(CONFIG.get_value('kafka_topic'), "test".encode('utf-8'))
#     producer.flush()
#     producer.close()
#     consumer = QuoteKafkaConsumer(bootstrap_servers=CONFIG.get_value('kafka_servers'))
#     consumer.process_messages(CONFIG.get_value('kafka_topic'))

# if __name__ == "__main__":
#     main()



from kafka import KafkaProducer, KafkaConsumer

# 生产者测试（端口19092）
producer = KafkaProducer(
    bootstrap_servers='120.238.196.91:19092',  # 替换为宿主机实际IP
    value_serializer=lambda x: x.encode('utf-8')
)
producer.send('test-topic', value='External test message')
producer.flush()  # 确保消息发送完成

# 消费者测试
consumer = KafkaConsumer(
    'test-topic',
    bootstrap_servers='120.238.196.91:19092',
    auto_offset_reset='earliest'  # 从最早消息开始消费
)
for msg in consumer:
    print(f"Received: {msg.value.decode()}")