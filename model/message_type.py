from dataclasses import dataclass
from typing import List, Dict, Any

@dataclass
class NodeDetails:
    name: str
    ip: str
    port: int
    exchanges: List[str]

@dataclass
class RegisterMessage:
    action: str = "register"
    node_details: NodeDetails

@dataclass
class HeartbeatMessage:
    action: str = "heartbeat"
    node_name: str
    timestamp: float

@dataclass
class TickerTaskMessage:
    action: str = "get_ticker_task"
    payload: Dict[str, Any]