
#一个单独股票的处理流程
from StockFilterApp.refresher.SingleStockWorker.BaseStockWorker import BaseStockWorker
from StockFilterApp.models import StockMetaInfo,StockSZHisTransactionDailyHfqTbl,StockSHHisTransactionDailyHfqTbl
from StockFilterApp.util import rabbit_deamon
from django.db.utils import IntegrityError
import traceback
from django.db.models import Max
import pandas as pd
import datetime
import akshare as ak
from StockFilterApp.filter_factory.Basic_Stock_Filter import StockFilterBasicDeamon 
from StockFilterApp.util.ak_retry_decorator import ak_retry_decorator

# 处理单个股票的历史交易记录
class TransHisDailyWorker(BaseStockWorker):
    def __init__(self,code_stock,name_stock,name_market,queue_name,target_market_tbl,hfq_tag):
        super().__init__(code_stock,name_stock,name_market,queue_name)
        self.hfq_tag = hfq_tag
        self.target_market_tbl  = target_market_tbl

    def record_df_to_db(self,df):
        if df is None:
            return
        for index ,dailyrow in df.iterrows():
            try:
                date_trans = dailyrow['日期']
                start_with = dailyrow['开盘']*100
                end_with = dailyrow['收盘']*100
                top_price = dailyrow['最高']*100
                bottom_price = dailyrow['最低']*100
                deal_volume = dailyrow['成交量']
                deal_sum = dailyrow['成交额']*100
                vibration_rate = dailyrow['振幅']*100
                diff_rate = dailyrow['涨跌幅']*100
                diff_amount = dailyrow['涨跌额']*100
                exchange_rate = dailyrow['换手率']*100
                try:
                    target_rec = self.target_market_tbl.objects.get(code_stock = self.code_stock,date_trans = date_trans)
                except:
                    target_rec = self.target_market_tbl.objects.create(
                        code_stock = self.code_stock,
                        date_trans = date_trans,
                        deal_volume = deal_volume,
                        deal_sum = deal_sum,
                        vibration_rate = vibration_rate,
                        diff_rate = diff_rate,
                        diff_amount = diff_amount,
                        exchange_rate = exchange_rate,
                        start_with = start_with,
                        end_with = end_with,
                        top_price = top_price,
                        bottom_price = bottom_price
                    )
            except Exception as e:
                err_str = traceback.format_exc()
                rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s]:%s ->%s'% (self.code_stock, self.name_stock,err_str))

    def get_trade_his_from_ak(self,code_stock,start_date,enddate_str):
        stock_trans_his_df = None
        @ak_retry_decorator
        def get_data_from_ak():  
            if self.hfq_tag:
                return ak.stock_zh_a_hist(symbol=code_stock, period="daily", start_date=start_date, end_date=enddate_str,adjust="hfq",timeout=300) # adjust="hfq"    
            else:
                return ak.stock_zh_a_hist(symbol=code_stock, period="daily", start_date=start_date, end_date=enddate_str,timeout=300) # adjust="hfq"
        try:
            stock_trans_his_df = get_data_from_ak() 
        except Exception as e:
            err_str = traceback.format_exc()
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s]:%s ->%s'% (self.code_stock, self.name_stock,err_str))
        return stock_trans_his_df


    def get_last_daily_rec(self,code_stock):    
        if self.hfq_tag:
            last_daily_rec = self.target_market_tbl.objects.filter(code_stock= code_stock,hfq_top_price__gt=0,hfq_bottom_price__gt=0).aggregate(Max('date_trans'))
        else:
            last_daily_rec = self.target_market_tbl.objects.filter(code_stock= code_stock,top_price__gt=0,bottom_price__gt=0).aggregate(Max('date_trans'))
        return last_daily_rec

    def process_refresh(self):
        try:
            target_meta_info = StockMetaInfo.objects.get(code_stock= self.code_stock)
            target_ipo_date = target_meta_info.ipo_date.strftime('%Y%m%d')
            last_daily_rec = self.target_market_tbl.objects.filter(code_stock= self.code_stock).aggregate(Max('date_trans'))
            daydiff = datetime.timedelta(days=1)
            if  last_daily_rec['date_trans__max'] is None:
                start_date = target_ipo_date
            else:
                start_date = last_daily_rec['date_trans__max'] + daydiff
                start_date = start_date.strftime('%Y%m%d')
            current_time = datetime.datetime.now()
            minute_of_day = current_time.hour*60+current_time.minute
            enddate = datetime.date.today()
            if minute_of_day<15*60+40 : # 下午3点40以后 可以读当日交易数据
                enddate = enddate - daydiff
            idx_wd,enddate = StockFilterBasicDeamon.get_pervious_work_date(enddate)
            enddate_str = enddate.strftime('%Y%m%d')
            if enddate_str <= start_date:
                return              
            retry_count = 0
            stock_zh_a_hist_df = None
            try:
                msg_ctt = '****** 准备更新数据:[%s]-[%s](%d) FROM %s -> %s' % (self.code_stock, self.name_stock,retry_count,start_date,enddate_str)
                rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt=msg_ctt)
                stock_zh_a_hist_df = self.get_trade_his_from_ak(self.code_stock,start_date,enddate_str)
            except KeyError as ke:
                rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误EKeyError:[%s]:%s ->%s'% (self.code_stock, self.name_stock,ke.__str__()))
            except Exception as e:
                rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误Exception:[%s]:%s ->%s'% (self.code_stock, self.name_stock,e.__str__()))
            self.record_df_to_db(stock_zh_a_hist_df)
        except Exception as e0:
            err_str = traceback.format_exc()
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误Exception:[%s]:%s ->%s'% (self.code_stock, self.name_stock,err_str))
