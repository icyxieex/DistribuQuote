from model import ExchangeTaskItem

class DistributeTaskItem(ExchangeTaskItem):
    def __init__(self,node_name:str,exchange:str,product:str,task_list:list):
        super().__init__(exchange,product,task_list)
        self.node_name = node_name
