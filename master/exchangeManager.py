# 交易所管理器
class ExchangeManager:
    def __init__(self):
        self.exchanges[] = []

    def add_exchange(self, exchange):
        self.exchanges.append(exchange)

    def get_exchange(self, exchange_name):
        return self.exchanges[exchange_name]