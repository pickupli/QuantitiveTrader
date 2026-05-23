
#一个单独股票的处理流程
from StockFilterApp.refresher.SingleStockWorker.BaseStockWorker import BaseStockWorker
from StockFilterApp.models import StockDividendHisTbl
from StockFilterApp.util import rabbit_deamon
from django.db.utils import IntegrityError
import traceback
import time
import random
import datetime
import akshare as ak
import requests
from StockFilterApp.util.ak_retry_decorator import ak_retry_decorator

class DividendWorker(BaseStockWorker):
    def __init__(self,code_stock,name_stock,name_market,queue_name):
        super().__init__(code_stock,name_stock,name_market,queue_name)

    def get_dividend_his_from_ak(self,code_stock,name_stock):
        stock_individual_info_em_df = None
        @ak_retry_decorator
        def get_data_from_ak():  
            return ak.stock_fhps_detail_em(symbol=code_stock)
        try:
            stock_individual_info_em_df = get_data_from_ak() 
        except requests.exceptions.ChunkedEncodingError as e:
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s]:%s ->%s'% (self.code_stock, self.name_stock,e.__str__()))
        except TypeError as e1:
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s]:%s ->%s'% (self.code_stock, self.name_stock,e1.__str__()))
        except Exception as e:
            err_str = traceback.format_exc()
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s]:%s ->%s'% (self.code_stock, self.name_stock,err_str))
        return stock_individual_info_em_df

    # 读取数据字段 第二个参数是 放大倍数
    def read_number(self,src,ration):
        try:
            return int(float(src)*ration)
        except:
            return 0

    # 读取日期字段
    def read_date(self,src):
        try:
            #return datetime.datetime.strptime(src,'%Y-%m-%d')
            from pandas._libs.tslibs.nattype  import NaTType
            if isinstance(src, NaTType):
                return None
            return src
        except:
            return None

    def process_refresh(self):
        try:
            stock_fhps_detail_em_df= self.get_dividend_his_from_ak(self.code_stock,self.name_stock)
            if stock_fhps_detail_em_df is None:
                return
            for index, detailRow in stock_fhps_detail_em_df.iterrows():
                try:
                    report_period = self.read_date(detailRow['报告期'])
                    dispose_date = self.read_date(detailRow['业绩披露日期'])
                    bonus_convert_share_total_rate = self.read_number(detailRow['送转股份-送转总比例'],100)
                    bonus_share_rate = self.read_number(detailRow['送转股份-送股比例'],100)
                    converted_share_rate = self.read_number(detailRow['送转股份-转股比例'],100)
                    bonus_cash_rate = self.read_number(detailRow['现金分红-现金分红比例'],100)
                    bonus_cash_desc = detailRow['现金分红-现金分红比例描述']
                    bonus_cash_dividend_rate = self.read_number(detailRow['现金分红-股息率'],1000000) 
                    bonus_cash_pershare = self.read_number(detailRow['每股收益'],100)
                    book_value_pershare = self.read_number(detailRow['每股净资产'],100)
                    capital_reserve_pershare = self.read_number(detailRow['每股公积金'],100)
                    retained_earnings_pershare = self.read_number(detailRow['每股未分配利润'],100)
                    yearonyear_growth_in_netprofit = self.read_number(detailRow['净利润同比增长'],100)
                    total_share_capital = self.read_number(detailRow['总股本'],1)
                    date_of_record = self.read_date(detailRow['股权登记日'])
                    exdividend_date = self.read_date(detailRow['除权除息日'])
                    rec_time = datetime.datetime.now()
                    if StockDividendHisTbl.objects.filter(code_stock = self.code_stock,report_period = report_period,dispose_date = dispose_date).count()==0:
                        StockDividendHisTbl.objects.create(
                        code_stock = self.code_stock,
                        name_stock = self.name_stock,
                        is_qualified = 1,
                        report_period = report_period,
                        dispose_date = dispose_date,
                        bonus_convert_share_total_rate = bonus_convert_share_total_rate,
                        bonus_share_rate = bonus_share_rate,
                        converted_share_rate = converted_share_rate,
                        bonus_cash_rate = bonus_cash_rate,
                        bonus_cash_desc = bonus_cash_desc,
                        bonus_cash_dividend_rate = bonus_cash_dividend_rate,
                        bonus_cash_pershare = bonus_cash_pershare,
                        book_value_pershare = book_value_pershare,
                        capital_reserve_pershare = capital_reserve_pershare,
                        retained_earnings_pershare = retained_earnings_pershare,
                        yearonyear_growth_in_netprofit = yearonyear_growth_in_netprofit,
                        total_share_capital = total_share_capital,
                        date_of_record = date_of_record,
                        exdividend_date = exdividend_date,
                        rec_time = rec_time
                    )
                except IntegrityError as e1:
                    pass
                    rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s]:%s ->IntegrityError'% (self.code_stock, self.name_stock))
                except Exception as e:
                    err_str = traceback.format_exc()
                    rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s]:%s ->%s'% (self.code_stock, self.name_stock,err_str))
        except Exception as e:
            err_str = traceback.format_exc()
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s]:%s ->%s'% (self.code_stock, self.name_stock,err_str))

