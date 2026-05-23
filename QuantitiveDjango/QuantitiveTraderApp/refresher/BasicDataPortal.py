from StockFilterApp.refresher import stock_refresh_deamons
from StockFilterApp.util import rabbit_deamon
from apscheduler.schedulers.background import BackgroundScheduler
from StockFilterApp.refresher.BasicStockRefresher import StockRefresherBasicDeamon
refresh_worker_list = []

def init_basic_deamon():
    refresh_worker_list.append(stock_refresh_deamons.StockShDailyTransHisDeamon(1)) 
    #refresh_worker_list.append(stock_his_daily_trans_refresher.StockShDailyTransHfqHisDeamon(2)) 
    refresh_worker_list.append(stock_refresh_deamons.StockSzDailyTransHisDeamon(2)) 
    #refresh_worker_list.append(stock_his_daily_trans_refresher.StockSzDailyTransHfqHisDeamon(4)) 
    refresh_worker_list.append(stock_refresh_deamons.StockDividendHisDeamon(3)) 
    #refresh_worker_list.append(stock_his_kdj_refresher.StockKDJHisDeamon()) 
    refresh_worker_list.append(stock_refresh_deamons.StockMetaRefreshDeamon(4)) 
    refresh_worker_list.append(stock_refresh_deamons.StockTradeDayRefreshDeamon(5)) 
    refresh_worker_list.append(stock_refresh_deamons.StockDataIntegrityCheckerDeamon(6)) 

def get_baisc_deamon_infos():
    global refresh_worker_list    
    info_dict=[]
    for buf in refresh_worker_list:        
        info_dict.append(buf.to_basic_refresher_info_dict())
    return info_dict

def get_refresher_job_size_infos():
    global refresh_worker_list    
    info_size_dict={}
    for buf in refresh_worker_list:
        info_size_dict.update({buf.index:buf.get_job_queue_size()})
    return info_size_dict

def start_refresher_worker(idx):
    global refresh_worker_list
    for index,buf_w in enumerate(refresh_worker_list):
        if buf_w.index ==idx:
            if not buf_w.is_alive():
                if buf_w.indicator:
                    target_worker = type(buf_w)(buf_w.index)
                    target_worker.start()
                    refresh_worker_list[index] = target_worker
                else:
                    buf_w.start()
                return
            else:
                raise Exception('[%d] 已经启动!' % idx)
    raise Exception('[%d] 不存在!' % idx)

def stop_refresher_worker(idx):
    global refresh_worker_list
    target_worker = None
    for index,buf_w in enumerate(refresh_worker_list):
        if buf_w.index ==idx:
            target_worker = buf_w
            for future in buf_w.stock_worker_list:
                future.cancel()
            buf_w.task_pool.shutdown(wait=False, cancel_futures=True)
            import time
            time.sleep(5)
            while not buf_w.task_pool._work_queue.empty():
                buf_w.task_pool._work_queue.get()
            refresh_worker_list[index] = type(target_worker)(buf_w.index)
            return
    if target_worker is None:
        raise Exception('[%d] 不存在!' % idx)

def clear_refresher_worker_job_queue(idx):
    global refresh_worker_list
    target_worker = None
    for index,buf_w in enumerate(refresh_worker_list):
        if buf_w.index ==idx:
            target_worker = buf_w            
            rabbit_deamon.clear_queue_rabbit(target_worker.job_queue_name)
            refresh_worker_list[index] = type(target_worker)(buf_w.index)
            return
    if target_worker is None:
        raise Exception('[%d] 不存在!' % idx)


def get_worker_info(worker,worker_name):
    if worker is None:        
        rtn_dict = StockRefresherBasicDeamon.get_dummy_worker_info_dict()
        rtn_dict.update({'NAME':worker_name})
        rtn_dict.update({'tag':0})
        return rtn_dict
    else:
        rtn_dict = worker.to_basic_worker_info_dict()
        rtn_dict.update({'NAME':worker_name})
        rtn_dict.update({'tag':1})
        return rtn_dict

# 自动启动任务
def start_trans_daily_his_daemon():
    start_refresher_worker(1)
    start_refresher_worker(2)

# 判断每日数据更新是否在运行中。如果在运行 在数据完整检查要暂停
def is_daily_refresher_active():
    for buf_deamon in refresh_worker_list:
        if isinstance(buf_deamon,stock_refresh_deamons.StockShDailyTransHisDeamon) and buf_deamon.is_alive():
            return True
        if isinstance(buf_deamon,stock_refresh_deamons.StockSzDailyTransHisDeamon) and buf_deamon.is_alive():
            return True
    return False

def init_web_starter():
    try:
        init_basic_deamon()
        rabbit_deamon.start_msg_comsumer()
        scheduler = BackgroundScheduler()
        #scheduler .add_job(start_meta_daemon, 'cron', day_of_week ='0,1,2,3,4', hour='10,16')        
        scheduler.add_job(start_trans_daily_his_daemon, 'cron', day_of_week ='0,1,2,3,4', hour='15',minute='35')        
        #scheduler .add_job(start_dividend_his_daemon, 'cron', day_of_week ='0,1,2,3,4', hour='15',minute='40')        
        scheduler.start()
    finally:
        pass
 
