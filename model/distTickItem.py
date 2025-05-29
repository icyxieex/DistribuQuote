from typing import List

class DistributeTickerItem:
    def __init__(self, exchange: str, product: str, symbol: List[str]):
        self.exchange = exchange
        self.product = product
        self.symbol = symbol

    def __repr__(self):
        return f"DistributeTickerItem(exchange='{self.exchange}', product='{self.product}', symbol={self.symbol})"

