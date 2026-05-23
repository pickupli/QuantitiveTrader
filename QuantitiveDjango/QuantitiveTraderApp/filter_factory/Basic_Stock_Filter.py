from abc import abstractmethod
from audioop import ratecv
from operator import mod
from threading import Thread
import akshare as ak
import datetime
import traceback
from concurrent.futures import ThreadPoolExecutor,as_completed,wait,ALL_COMPLETED 
from StockFilterApp.models import StockMetaInfo,StockFiltedDetailTbl,TradeDayTbl
from StockFilterApp.filter_factory.FilterDeamonFactory import FilterDeamonFactory
import chinese_calendar 

class StockFilterBasicDeamon(Thread):
    Filter_Worker_Pool_Dict = {}
    _WR_TYPE = 'WILLIAM_FILTER'
    _KDJ_TYPE = 'KDJ_FILTER'
    _VIVRATION_TYPE = 'VIBRATION_FILTER'
    _DIVIDEND_TYPE = 'DIVIDEND_FILTER'

    Filter_Name_Map = {_WR_TYPE:"威廉指数",_VIVRATION_TYPE:"振幅",_DIVIDEND_TYPE:"分红率",_KDJ_TYPE:"KDJ指数"}
    Filter_Parameter_Name_Map = {
        _WR_TYPE:{"date_1_filter":'截至日期','param_a':'日期跨度','param_b':'指数阈值'},
        _KDJ_TYPE:{"date_1_filter":'截至日期','param_a':'日期跨度','param_b':'D值阈值'},
        _VIVRATION_TYPE:{"date_1_filter":'截至日期','param_a':'日期跨度','param_b':'震幅阈值'},
        _DIVIDEND_TYPE:{"date_1_filter":'目标年度','param_a':'分红率阈值'}
    }

    # 所有的日期变量 day 结束是字符串 date结束是datetime 类型
    def __init__(self):   
        self.indicator = False     
        self.src_record_id = None
        self.record_code = None
        self.FILTER_TYPE = None
        self.task_pool=ThreadPoolExecutor(1)
        self.start_date = None
        self.end_date = None
        self.day_span =None
        self.thresh_hold =None
        self.waiting_stock_list = []
        self.cur_pos = 0
        super().__init__()
    def run(self):
        try:
            # print('**[%s]-[%d]' % (self.task_pool._shutdown,self.task_pool._work_queue.qsize()))
            src_stock_list =[]
            if self.src_record_id is not None and self.src_record_id>0:
                  src_stock_list = StockFiltedDetailTbl.objects.filter(code_rec= self.src_record_id,is_qualified=1).values_list('code_stock', flat=True) 
            #all_stock_list = StockMetaInfo.objects.filter(market_stock = self.market_name)
            exclude_values = StockFiltedDetailTbl.objects.filter(code_rec=self.record_code).values_list('code_stock', flat=True)
            if len(src_stock_list)==0:
                all_stock_list = StockMetaInfo.objects.all().only('code_stock').exclude(code_stock__in=exclude_values)
            else:
                all_stock_list = StockMetaInfo.objects.filter(code_stock__in=src_stock_list).only('code_stock').exclude(code_stock__in=exclude_values)
            stock_info_list = []
            for buf_stock in all_stock_list:
                stock_info_list.append([buf_stock.code_stock,buf_stock.name_stock,buf_stock.market_stock,self.start_date,self.end_date,self.thresh_hold])
            self.waiting_stock_list =stock_info_list
            total_size = len(all_stock_list)
            self.cur_pos = 0
            worker_pool = [ self.task_pool.submit(self.calculate_rate,b_s)  for b_s in stock_info_list]
            for future in as_completed(worker_pool):
                self.worker_done(future.result())
                self.cur_pos = self.cur_pos+1
            print('---------各个任务已经执行完毕-----------')
            wait(worker_pool, return_when=ALL_COMPLETED)
            print('---------ALL_COMPLETED-----------')
            self.job_done()
            self.indicator = True
        except Exception as e:
            traceback.print_exc()
    
    @abstractmethod
    def worker_done(self,worker_result):
        pass
    @abstractmethod
    def job_done(self):
        pass

    @abstractmethod
    def calculate_rate(self):
        pass


    def to_filter_worker_info_dict(self):
        rtn_dict={
            'market_name':self.market_name,
            'end_day':self.end_date.strftime('%Y-%m-%d'),
            'day_span':self.day_span,
            'threshhold':self.thresh_hold,
            'indicator':self.indicator,
            'queue_size':self.task_pool._work_queue.qsize(),
            'cur_position':self.cur_pos,
            'pool_status_is_shutdown':self.task_pool._shutdown
        }
        return rtn_dict

    @staticmethod
    def base_get_filter_worker_pool(rec_code):
        rtn_pool=StockFilterBasicDeamon.Filter_Worker_Pool_Dict.get(rec_code)
        return rtn_pool


    def get_filter_worker_pool(self):
        rtn_pool=self.Filter_Worker_Pool_Dict.get(self.record_code)
        return rtn_pool


    def set_filter_worker_pool(self,pool_obj):
        self.Filter_Worker_Pool_Dict[self.record_code]=pool_obj


    def clear_filter_worker_pool(self):
        try:
            self.Filter_Worker_Pool_Dict.pop(self.record_code)
        except:
            pass

    def clear_filter_deamon(self):
        try:
            FilterDeamonFactory.clear_Filter_Deamon(self.record_code)
        except:
            pass

    # 读取给定日前的span个交易日起始日期
    @staticmethod
    def get_last_trade_day_span(end_day,span):
        e_idx,end_day = StockFilterBasicDeamon.get_pervious_work_date(end_day)
        start_date = TradeDayTbl.objects.get(id_trade_day=e_idx-span+1).trade_date
        return start_date,end_day


    @staticmethod
    def get_pervious_work_date(t_date: datetime.date):
        target_day = TradeDayTbl.objects.filter(trade_date = t_date).first()
        if target_day is not None:
            return target_day.id_trade_day ,target_day.trade_date
        else:
            t_date = t_date - datetime.timedelta(days=1)
            return StockFilterBasicDeamon.get_pervious_work_date(t_date)

    @staticmethod
    def count_workday_in_span(start_day,end_day):
        cnt=0
        if start_day>end_day:
            raise Exception('起始日期不能晚于开始日期')
        target_day = start_day
        while target_day <= end_day:
            if chinese_calendar.is_workday(target_day):
                cnt = cnt+1
            target_day=target_day +datetime.timedelta(days=1)  
        return cnt


    @staticmethod
    def get_last_workday_span(end_day,span):
        end_day = StockFilterBasicDeamon.get_pervious_work_date(end_day)
        guess_span = span+ (span//7)*2
        start_day = end_day + datetime.timedelta(days=-guess_span)
        cur_span = StockFilterBasicDeamon.count_workday_in_span(start_day,end_day)
        if span!=cur_span:
            start_day = start_day + datetime.timedelta(days=cur_span-span)
        return  [start_day,end_day]

    # 计算从今天计算 上一个有效的交易日
    @staticmethod
    def get_pervious_trade_date():
        daydiff = datetime.timedelta(days=1)
        current_time = datetime.datetime.now()
        minute_of_day = current_time.hour*60+current_time.minute
        enddate = datetime.date.today()
        if minute_of_day<15*60+40 : # 下午3点40以后 可以读当日交易数据
            enddate = enddate - daydiff
        idx_wd,enddate = StockFilterBasicDeamon.get_pervious_work_date(enddate)
        return enddate


