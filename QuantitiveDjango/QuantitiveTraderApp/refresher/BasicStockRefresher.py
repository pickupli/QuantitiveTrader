from abc import abstractmethod
from threading import Thread
import akshare as ak
import traceback
import threading
from concurrent.futures import ThreadPoolExecutor,as_completed,wait,ALL_COMPLETED 
from StockFilterApp.models import StockMetaInfo,StockFiltedDetailTbl
from StockFilterApp.util import rabbit_deamon

class StockRefresherBasicDeamon(Thread):
    class DataAlreadyInserted(Exception):
        def __init__(self,txt):
            super().__init__(txt)

    # 所有的日期变量 day 结束是字符串 date结束是datetime 类型
    # share_thread_pool = ThreadPoolExecutor(10)
    def __init__(self):
        super().__init__()
        self.pool_size = 1
        self.index = 0
        self.indicator = False     
        self.src_stock_list=[]
        self.cur_pos = 0
        self.total_size = 0 
        self.task_pool = ThreadPoolExecutor(self.pool_size)
        self.worker_name = 'REFRESHER'
        self.stock_worker_list =[]
        self.job_queue_name = ''
        self.counter_lock = threading.Lock()
    def increase_counter(self):
        with self.counter_lock:
            self.cur_pos = self.cur_pos+1

    # 读取等待被执行的消息队列长度
    def get_job_queue_size(self):
        try:
            return rabbit_deamon.get_queue_size_rabbit(self.job_queue_name)
        except:
            return 0;

    def get_stock_list(self):
        stock_info_name_code_list = StockMetaInfo.objects.filter()
        single_share_workers = []
        for t_share_code_name in stock_info_name_code_list:
            single_share_workers.append([t_share_code_name.code_stock,t_share_code_name.name_stock,t_share_code_name.market_stock])
        self.total_size = len(single_share_workers)
        return single_share_workers

    def run(self):
        try:
            if self.get_job_queue_size()==0:
                # rabbit_deamon.clear_queue_rabbit(self.job_queue_name)            
                stock_info_list = self.get_stock_list()
                rabbit_deamon.send_job_to_rabbit(que_name=self.job_queue_name,msg_type='job',job_infos=stock_info_list)
            for buf_i in range(0,self.pool_size):
                self.stock_worker_list.append(self.task_pool.submit(self.comsume_from_job_queue)) 
            for future in as_completed(self.stock_worker_list):                
                buf = future.result()
                self.worker_done(buf)
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt='全部刷新Worker已经执行完毕-[%s]INDEX:[%d]' % (self.worker_name, self.index))        
            wait(self.stock_worker_list, return_when=ALL_COMPLETED)
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt=('---------[%s]刷新任务 ALL_COMPLETED-----------' % (self.worker_name)))        
            self.job_done()            
        except Exception as e:
            self.job_done()            
            traceback.print_exc()
    
    @abstractmethod
    def process_a_stock(self,stock_info:tuple):
        pass

    def comsume_from_job_queue(self):
        next_stock,delivery_tag = rabbit_deamon.get_a_job_rabbit(self.job_queue_name)
        while next_stock is not None:
            stock_info = tuple(next_stock['msg_content'])
            self.process_a_stock(stock_info)
            next_stock,delivery_tag = rabbit_deamon.get_a_job_rabbit(self.job_queue_name)
            self.increase_counter()
        rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='结束一个JOD-[%s]INDEX:[%d]' % (self.worker_name, self.index))        

    def worker_done(self,stock_info):
        pass

    def job_done(self):
        self.cur_pos = 0        
        self.indicator = True

    def to_basic_refresher_info_dict(self):
        def is_pool_running():
            # 检查任务队列是否为空
            if self.task_pool._work_queue.qsize() > 0:
                return 1
            # 检查是否有线程正在运行
            for thread in self.task_pool._threads:
                if thread.is_alive():
                    return 1
            return 0        
        rtn_dict={
            'index':self.index,
            'worker_name':self.worker_name,
            'is_alive':self.is_alive(),
            'indicator':self.indicator,
            'total_size':self.total_size,
            'woker_size':len(self.task_pool._threads),
            'pool_status':is_pool_running(),
            'cur_position':self.cur_pos,
            'job_queue_name':self.job_queue_name,
            'job_queue_size':0,
            'job_size_indicator':False,
        
        }
        return rtn_dict

    @staticmethod
    def get_dummy_worker_info_dict():
        rtn_dict={
            'indicator':0,
            'queue_size':0,
            'cur_position':0,
            'pool_status_is_shutdown':True
        }
        return rtn_dict
 