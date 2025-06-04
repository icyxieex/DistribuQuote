class Quote:
    def __init__(self, timestamp: int, 
                exchange: str, 
                product: str, 
                symbol: str, 
                last_price: float, 
                bid_price: float, 
                bid_size: float, 
                ask_price: float, 
                ask_size: float,
                base_coin: str,
                quote_coin: str,
                ):
        self.request_ts = timestamp
        self.exchange = exchange
        self.product = product
        self.symbol = symbol
        self.last_price = last_price
        self.bid_price = bid_price
        self.bid_size = bid_size
        self.ask_price = ask_price
        self.ask_size = ask_size 
        self.base_coin = base_coin
        self.quote_coin = quote_coin
    
    def to_dict(self):
        return {
            "request_ts": self.request_ts,
            "exchange": self.exchange,
            "product": self.product,
            "symbol": self.symbol,
            "last_price": self.last_price,
            "bid_price": self.bid_price,
            "bid_size": self.bid_size,
            "ask_price": self.ask_price,
            "ask_size": self.ask_size,
            "base_coin": self.base_coin,
            "quote_coin": self.quote_coin
        }

    def key_to_list(self):
        return [
            'request_ts', 'exchange', 'product', 'symbol',
            'last_price', 'bid_price', 'bid_size',
            'ask_price', 'ask_size',"base_coin","quote_coin"
        ]

    def __str__(self):
        return f"Quote(timestamp={self.timestamp}, exchange={self.exchange}, product={self.product}, symbol={self.symbol}, last_price={self.last_price}, bid_price={self.bid_price}, bid_size={self.bid_size}, ask_price={self.ask_price}, ask_size={self.ask_size}, base_coin={self.base_coin}, quote_coin={self.quote_coin})"