import akshare as ak
from StockFilterApp.models import StockMetaInfo
from django.db.models import Max
from StockFilterApp.util import rabbit_deamon
from StockFilterApp.refresher.BasicStockRefresher import StockRefresherBasicDeamon
from StockFilterApp.refresher.SingleStockWorker.DataIntegriyCheckWorker import DataIntegriyCheckWorker
from StockFilterApp.util.ak_retry_decorator import ak_retry_decorator
import requests
import traceback

#后复权记录
from StockFilterApp.refresher.SingleStockWorker.StockDailyRefreshWorker import StockDailyRefreshWorker
class StockShDailyTransHisDeamon(StockRefresherBasicDeamon): 
    def __init__(self,index):
        super().__init__()
        self.index = index
        self.hfq_tag = False
        self.market_name = '上交所'
        self.worker_name = '上交所交易记录'
        self.queue_name = rabbit_deamon.Sh_Trans_Log_Que
        self.job_queue_name = rabbit_deamon.Trans_sh_His_Job_Que
    def get_stock_list(self):
        # 上海主板A股
        stock_info_sh_name_code_list = StockMetaInfo.objects.filter(market_stock=self.market_name ) # ,code_stock ='600653'
        stock_info_list = []
        self.total_size = len(stock_info_sh_name_code_list)
        for t_share_code_name in stock_info_sh_name_code_list:
            stock_info_list.append([t_share_code_name.code_stock,t_share_code_name.name_stock,self.market_name])
        return stock_info_list

    # refresh_stock_daily_trans_his
    def process_a_stock(self,stock_info):
        code_stock ,name_stock,market_stock = stock_info
        daily_refresher = StockDailyRefreshWorker(code_stock)
        daily_refresher.process_daily_refresh()

    def job_done(self):
        super().job_done()

class StockSzDailyTransHisDeamon(StockShDailyTransHisDeamon):
    def __init__(self,index):
        super().__init__(index)
        self.index = index
        self.hfq_tag = False
        self.target_market_tbl = None
        self.queue_name = None
        self.market_name = '深交所'
        self.worker_name = '深交所交易记录'
        #self.target_market_tbl = StockSZHisTransactionDailyTbl
        self.job_queue_name = rabbit_deamon.Trans_sz_His_Job_Que
        self.queue_name = rabbit_deamon.Sz_Trans_Log_Que

#个股完整性检查守护程序
class StockDataIntegrityCheckerDeamon(StockRefresherBasicDeamon): 
    def __init__(self,index):
        super().__init__()
        self.index = index
        self.hfq_tag = False
        self.worker_name = '个股数据完整性检查'
        self.queue_name = rabbit_deamon.Trans_His_Recheck_Que
        self.job_queue_name = rabbit_deamon.Stock_Integrity_Check_Job_Que

    def process_a_stock(self,stock_info):
        code_stock ,name_stock,market_stock = stock_info
        daily_checker = DataIntegriyCheckWorker(code_stock,name_stock,self.queue_name)
        daily_checker.process_refresh()

    def job_done(self):
        super().job_done()

# 交易日数据同步
from StockFilterApp.models import TradeDayTbl
class StockTradeDayRefreshDeamon(StockRefresherBasicDeamon):
    def __init__(self,index):
        super().__init__()
        self.index = index
        self.queue_name = None
        self.worker_name = '交易日数据更新'

    def get_stock_list_from_ak(self):
        stock_list_df = None
        @ak_retry_decorator
        def get_data_from_ak():  
            return ak.tool_trade_date_hist_sina()
        stock_list_df = get_data_from_ak() 
        return stock_list_df

    def get_stock_list(self):
        try:
            # 上海主板A股
            trade_day_list = self.get_stock_list_from_ak() 
            max_id = TradeDayTbl.objects.aggregate(max_index=Max('id_trade_day')).get('max_index')
            total_count = TradeDayTbl.objects.count()
            if total_count != (max_id+1):
                TradeDayTbl.objects.all().delete()
                max_id = 0
            for index,day_info in trade_day_list.iloc[max_id:].iterrows():
                try:
                    TradeDayTbl.objects.create(
                        id_trade_day = index,
                        trade_date = day_info[0]
                    )
                except Exception as e1:
                    pass
            return []
        except Exception as e:
            return []

# 基础META信息同步
import numpy as np
from StockFilterApp.refresher.SingleStockWorker.MetaInfoWorker import MetaInfoWorker
class StockMetaRefreshDeamon(StockRefresherBasicDeamon):
    def __init__(self,index):
        super().__init__()
        self.index = index
        self.queue_name = rabbit_deamon.Stock_Meta_Que
        self.worker_name = '个股详情更新'
        self.indicator = False
        self.src_stock_list=[]
        self.cur_pos = 0
        self.total_size = 0 
        self.job_queue_name = rabbit_deamon.Meta_Info_Job_Que

    def get_sh_stock_info_list_ak(self):
        stock_list = None
        @ak_retry_decorator
        def get_data_from_ak():  
            return ak.stock_info_sh_name_code()
        try:
            stock_list = get_data_from_ak() 
        except Exception as e:
            stock_list =[]
        return stock_list

    def get_sz_stock_info_list_ak(self):
        stock_list = None
        @ak_retry_decorator
        def get_data_from_ak():  
            return ak.stock_info_sz_name_code(symbol="A股列表")
        try:
            stock_list = get_data_from_ak() 
        except Exception as e:
            stock_list =[]
        return stock_list


    # 个股列表跟新 需要从AK直接拿。以免有新股发行 或者有个股信息更爱ST PT 等等
    def get_stock_list(self):
        sh_df = self.get_sh_stock_info_list_ak()
        sh_codes = np.array(sh_df[['证券代码', '证券简称']]) 
        col_A = sh_df['证券代码'].values
        col_B = sh_df['证券简称'].values
        fixed_array = np.full_like(col_A, '上交所')
        fixed_array_b = np.full_like(col_A, '')
        sh_codes = np.column_stack((col_A,col_B,fixed_array ,fixed_array_b)).tolist()
        sz_main = self.get_sz_stock_info_list_ak()  # 主板
        #sz_codes = np.array(sz_main[['A股代码', 'A股简称']]) 
        col_A = sz_main['A股代码'].values
        col_B = sz_main['A股简称'].values
        col_C = sz_main['所属行业'].values
        fixed_array = np.full_like(col_A, '深交所')
        sz_codes = np.column_stack((col_A,col_B, fixed_array,col_C)).tolist()
        sh_codes.extend(sz_codes)
        return sh_codes

    def process_a_stock(self,stock_info):
        code_stock ,name_stock,market_stock,market_sec_stock = stock_info
        worker = MetaInfoWorker(code_stock ,name_stock,market_stock,market_sec_stock,self.queue_name)
        worker.process_refresh()

# 分红情况更新守护进程
from StockFilterApp.refresher.SingleStockWorker.DividendWorker import DividendWorker
class StockDividendHisDeamon(StockRefresherBasicDeamon):
    def __init__(self,index):
        super().__init__()
        self.index = index
        self.queue_name = rabbit_deamon.Dividend_His_Log_Que
        self.worker_name = '股息率数据'
        self.indicator = False     
        self.src_stock_list=[]
        self.cur_pos = 0
        self.total_size = 0 
        self.job_queue_name = rabbit_deamon.His_Dividend_Job_Que

    def process_a_stock(self,stock_info):
        code_stock ,name_stock,market_stock = stock_info
        worker = DividendWorker(code_stock ,name_stock,market_stock,self.queue_name)
        worker.process_refresh()

