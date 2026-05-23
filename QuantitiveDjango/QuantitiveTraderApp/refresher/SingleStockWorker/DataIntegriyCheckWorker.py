
#一个单独股票的处理流程
from StockFilterApp.refresher.SingleStockWorker.BaseStockWorker import BaseStockWorker
from StockFilterApp.models import StockMetaInfo,StockSZHisTransactionDailyHfqTbl,StockSHHisTransactionDailyHfqTbl,StockSZHisTransactionDailyTbl,StockSHHisTransactionDailyTbl,StockRateKdjTbl,StockRateMacdTbl
from StockFilterApp.util import rabbit_deamon
import traceback
import datetime
import akshare as ak
from StockFilterApp.filter_factory.Basic_Stock_Filter import StockFilterBasicDeamon 
import requests
from StockFilterApp.refresher import BasicDataPortal
import time
from StockFilterApp.util.ak_retry_decorator import ak_retry_decorator

# 处理单个股票的历史交易记录
class DataIntegriyCheckWorker(BaseStockWorker):
    def __init__(self,code_stock,name_stock,name_market,queue_name):
        super().__init__(code_stock,name_stock,name_market,queue_name)
    
    def get_trade_his_from_ak(self,code_stock,start_date,enddate_str):
        his_trans_df = None
        @ak_retry_decorator
        def get_data_from_ak():  
            return ak.stock_zh_a_hist(symbol=code_stock, period="daily", start_date=start_date, end_date=enddate_str,timeout=300) # adjust="hfq"
        try:
            his_trans_df = get_data_from_ak() 
        except Exception as e:
            err_str = traceback.format_exc()
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s]:%s ->%s'% (self.code_stock, self.name_stock,err_str))
        return his_trans_df

    def process_refresh(self):
        try:
            while BasicDataPortal.is_daily_refresher_active():
                #rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt='等待每日数据更新结束再尝试:[%s]:%s'% (self.code_stock, self.name_stock))
                time.sleep(10*60) # 等待60秒
            target_meta_info = StockMetaInfo.objects.get(code_stock= self.code_stock)
            target_ipo_date = target_meta_info.ipo_date.strftime('%Y%m%d')
            daydiff = datetime.timedelta(days=1)
            start_date = target_ipo_date
            current_time = datetime.datetime.now()
            minute_of_day = current_time.hour*60+current_time.minute
            enddate = datetime.date.today()
            if minute_of_day<15*60+40 : # 下午3点40以后 可以读当日交易数据
                enddate = enddate - daydiff
            idx_wd,enddate = StockFilterBasicDeamon.get_pervious_work_date(enddate)
            endday = enddate.strftime('%Y%m%d')
            his_df = self.get_trade_his_from_ak(self.code_stock,start_date,endday)
            ak_his_count = his_df.shape[0]
            # StockSZHisTransactionDailyHfqTbl,StockSHHisTransactionDailyHfqTbl,StockSZHisTransactionDailyHfqTbl,StockSHHisTransactionDailyHfqTbl
            if target_meta_info.market_stock == '上交所':
                bfq_count = StockSHHisTransactionDailyTbl.objects.filter(code_stock = self.code_stock).count()
                hfq_count = StockSHHisTransactionDailyHfqTbl.objects.filter(code_stock = self.code_stock).count()
            else:
                bfq_count = StockSZHisTransactionDailyTbl.objects.filter(code_stock = self.code_stock).count()
                hfq_count = StockSZHisTransactionDailyHfqTbl.objects.filter(code_stock = self.code_stock).count()
            kdj_count = StockRateKdjTbl.objects.filter(code_stock = self.code_stock).count()            
            macd_count = StockRateMacdTbl.objects.filter(code_stock = self.code_stock).count()            

            if (ak_his_count-(bfq_count+hfq_count+kdj_count+macd_count))==0:
                target_meta_info.is_integrated = 1
            else:
                target_meta_info.is_integrated = 0
            target_meta_info.time_check = datetime.datetime.now()
            target_meta_info.save()
        except Exception as e0:
            err_str = traceback.format_exc()
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误Exception:[%s]:%s ->%s'% (self.code_stock, self.name_stock,err_str))
