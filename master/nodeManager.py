from abc import ABC, abstractmethod
from typing import Dict, List, Optional 

class INodeManager(ABC):
    @abstractmethod
    def register_node(self,node_name:str,node_ip:str,node_port:int,exchanges:list):
        pass
    
    @abstractmethod
    def unregisterNode(self,node_name:str,node_ip:str,node_port:int,exchanges:list):
        pass

    @abstractmethod
    def updateNode(self,node_name:str,node_ip:str,node_port:int,exchanges:list):
        pass

    @abstractmethod
    def getNodeList(self):
        pass

    @abstractmethod
    def getHeartbeat(self):
        pass
    
    @abstractmethod
    def getNode(self,node_name:str):
        pass


    def relaod(self):
        pass

    def saveNodeToYaml(self):
        pass

    def loadNodeFromYaml(self):
        pass

class NodeManager(INodeManager):
    def __init__(self):
        # 一个由node_name,node_ip,node_port,exchange组成的列表
        self.node_list = []
