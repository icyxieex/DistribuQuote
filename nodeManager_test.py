# 测试nodeManager

from master import NodeManager
import asyncio
from aiohttp import web

node_manager = NodeManager()
async def main():
    ws = web.WebSocketResponse(heartbeat=30.0) 
    node_1 = {
        "node_name":"test_node",
        "node_ip":"127.0.0.1",
        "node_port":8080,
        "exchanges":["gateio"],
        "ws":ws
    }

    node_2 = {
        "node_name":"test_node_2",
        "node_ip":"127.0.0.1",
        "node_port":8081,
        "exchanges":["binance"],
        "ws":None
    }
    

    await node_manager.register_node_details(node_1["node_name"],node_1["node_ip"],node_1["node_port"],node_1["exchanges"],node_1["ws"])
    await node_manager.register_node_details(node_2["node_name"],node_2["node_ip"],node_2["node_port"],node_2["exchanges"],node_2["ws"])

    # 更新下心跳
    node_manager.update_node_heartbeat(node_1["node_name"])
    node_manager.update_node_heartbeat(node_2["node_name"])
    # 获取节点列表
    print(node_manager.get_node_list())

    # 获取活跃节点列表
    print(node_manager.get_alive_node_list())

    # 获取节点
    print(node_manager.get_node(node_1["node_name"]))

    # 保存节点列表
    node_manager.save_nodes_to_yaml("nodes.yaml")

    # 注销节点
    # node_manager.unregister_node(node_2["node_name"])

    # 关闭所有连接并清理节点列表
    # await node_manager.close_all_connections_and_clear()

    
if __name__ == "__main__":
    asyncio.run(main())