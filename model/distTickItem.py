from typing import List

class DistributeTickerItem:
    def __init__(self, exchange: str, type: str, symbol: List[str]):
        self.exchange = exchange
        self.type = type
        self.symbol = symbol

    def __repr__(self):
        return f"DistributeTickerItem(exchange='{self.exchange}', type='{self.type}', symbol={self.symbol})"

