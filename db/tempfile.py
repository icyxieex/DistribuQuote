import os
import lzma
import pickle
from tool.common import generate_client_order_id
from db.clickhousConn import ClickHouseConn
from datetime import datetime
import time
import traceback
from model.quote import Quote
import asyncio
from tool.logger import Logger
import threading

class TempFileInserter:
    def __init__(self,logger:Logger,upload_dir:str,clickhouse_conn:ClickHouseConn,table_name:str):
        self.upload_dir = upload_dir
        self.error_count = 0
        self.inserted_rows = 0
        self.status = 1
        self.clickhouse_conn = clickhouse_conn
        self.loop_task = None
        self.logger = logger
        self._lock = threading.Lock()
        self.table_name = table_name

    def file_write(self,data:list,timestamp:int):
        random_id = generate_client_order_id()
        final_path = os.path.join(self.upload_dir, f"{timestamp}_{random_id}.output.xz")
        temp_path = final_path + ".tmp"

        with lzma.open(temp_path, 'wb') as f:
            pickle.dump(data, f, protocol=pickle.HIGHEST_PROTOCOL)

        os.rename(temp_path, final_path)

    def try_upload(self, max_total_rows=500000):
        files = sorted(f for f in os.listdir(self.upload_dir) if f.endswith(".xz"))
        if not files:
            self.status = 0
            print("No files to upload")
            return

        combined_data = []
        files_to_delete = []

        for file in files:
            full_path = os.path.join(self.upload_dir, file)
            try:
                with lzma.open(full_path, "rb") as f:
                    data = pickle.load(f)
                    if isinstance(data, list):
                        combined_data.extend(data)
                        files_to_delete.append(full_path)

                if len(combined_data) >= max_total_rows:
                    break  # 达到最大行数提前上传
            except Exception as e:
                print(f"Failed to load {file}: {e}")
                self.error_count += 1
                if self.error_count >= 10:
                    self.logger.error(f"Failed to load {file}: {e}")
                continue

        if not combined_data:
            return

        retry_count = 0
        max_retries = 5
        while retry_count < max_retries:
            try:
                self.clickhouse_conn.insert(
                    table_name=self.table_name,
                    data=combined_data,
                    columns=Quote.key_to_list()
                )
                self.logger.info(f"[{datetime.now()}] 成功上传 {len(combined_data)} 行数据 到 {self.table_name}")
                
                for path in files_to_delete:
                    os.remove(path)
                print(f"[{datetime.now()}] Uploaded {len(combined_data)} rows from {len(files_to_delete)} files")
                self.inserted_rows = len(combined_data)
                self.status = 0
                self.error_count = 0
                break
            except Exception as e:
                if "SESSION_IS_LOCKED" in str(e):
                    retry_count += 1
                    self.logger.warning(f"Session locked, retrying {retry_count}/{max_retries}...")
                    time.sleep(2 ** retry_count)  # Exponential backoff
                else:
                    self.error_count += 1
                    if self.error_count >= 10:
                        self.logger.error(f"Insert failed: {e}")
                        self.logger.debug(traceback.format_exc())
                    break
    
    def start(self):
        with self._lock:
            if self.loop_task and not self.loop_task.done():
                self.logger.warning("Upload loop is already running.")
                return self.loop_task
        
            try:
                self.loop_task = asyncio.create_task(self.loop())
                self.logger.info("Uploader loop started.")
                return self.loop_task
            except RuntimeError as e:
                self.logger.error(f"Failed to start uploader loop, no running event loop: {e}")
                return None

    def stop(self):
        if self.loop_task:
            self.loop_task.cancel()

    async def loop(self,interval:int=10):
        while True:
            self.status = 1
            max_total_rows = 500000
            start_time = time.time()
            print('Starting new round...')
            self.try_upload(max_total_rows)
            end_time = time.time()
            print(f"Upload time: {end_time - start_time:.2f} seconds. Round Finished.")
            
            # 无论成功还是失败都要休眠，避免死循环
            if self.status == 0 and self.inserted_rows <= max_total_rows:
                await asyncio.sleep(interval)
            else:
                # 失败时使用更长的延迟，减少对系统的压力
                failure_interval = min(interval * 3, 60)  # 最长60秒
                print(f"Upload failed, waiting {failure_interval} seconds before retry...")
                await asyncio.sleep(failure_interval)
       
