from typing import Dict, Any
class ExchangeTaskItem:
    def __init__(self, exchange:str,product:str,task_list:list):
        self.exchange = exchange
        self.product = product
        self.task_list = task_list

    def to_dict(self) -> Dict[str, Any]:
        return {
            "exchange":self.exchange,
            "product":self.product,
            "task_list":self.task_list
        }

    def __str__(self):
        return f"ExchangeTaskItem(exchange={self.exchange}, product={self.product}, task_list={self.task_list})"