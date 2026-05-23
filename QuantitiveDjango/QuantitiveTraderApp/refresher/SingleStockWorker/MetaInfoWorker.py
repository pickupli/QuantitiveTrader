
#一个单独股票的处理流程
from cmath import isnan
from StockFilterApp.refresher.SingleStockWorker.BaseStockWorker import BaseStockWorker
from StockFilterApp.models import StockMetaInfo
from StockFilterApp.util import rabbit_deamon
import traceback
import akshare as ak
import requests
import time
import random
import datetime
from StockFilterApp.util.ak_retry_decorator import ak_retry_decorator


class MetaInfoWorker(BaseStockWorker):
    def __init__(self,code_stock,name_stock,name_market,market_sec_stock,queue_name):
        self.code_stock= code_stock
        self.name_stock=name_stock
        self.name_market=name_market
        self.market_sec_stock = market_sec_stock
        self.queue_name =queue_name

    def record_kdj_into_db(self):
        pass

    def get_metainfo_from_ak(self):
        stock_individual_info_em_df = None
        @ak_retry_decorator
        def get_data_from_ak():  
            return ak.stock_individual_info_em(symbol=self.code_stock)
        try:
            stock_individual_info_em_df = get_data_from_ak() 
        except Exception as e:
            err_str = traceback.format_exc()
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s]:%s ->%s'% (self.code_stock, self.name_stock,err_str))
        return stock_individual_info_em_df

    def process_refresh(self):
        try:
            stock_individual_info_em_df = self.get_metainfo_from_ak()
            p_name_stock = stock_individual_info_em_df[stock_individual_info_em_df['item']=='股票简称']['value'].values[0]
            p_total_market_value = stock_individual_info_em_df[stock_individual_info_em_df['item']=='总市值']['value'].values[0]
            p_total_circulation_value = stock_individual_info_em_df[stock_individual_info_em_df['item']=='流通市值']['value'].values[0]
            p_sector_stock = stock_individual_info_em_df[stock_individual_info_em_df['item']=='行业']['value'].values[0]
            p_IPO_DATE = str(stock_individual_info_em_df[stock_individual_info_em_df['item']=='上市时间']['value'].values[0])
            str_ipo_date = p_IPO_DATE[0:4]+'-'+p_IPO_DATE[4:6]+'-'+p_IPO_DATE[6:8]
            p_total_volume_stock = stock_individual_info_em_df[stock_individual_info_em_df['item']=='总股本']['value'].values[0]
            p_total_circulation_stock = stock_individual_info_em_df[stock_individual_info_em_df['item']=='流通股']['value'].values[0]
            try:
                buf_stock_info = StockMetaInfo.objects.get(code_stock=self.code_stock)
                buf_stock_info.name_stock = p_name_stock
                buf_stock_info.total_market_value = p_total_market_value
                buf_stock_info.total_circulation_value = p_total_circulation_value
                buf_stock_info.sector_stock = p_sector_stock
                buf_stock_info.total_volume_stock = p_total_volume_stock
                buf_stock_info.total_circulation_stock = p_total_circulation_stock
                buf_stock_info.modify_time = datetime.datetime.now()
                buf_stock_info.save()
                rabbit_deamon.send_msg_to_rabbit(que_name=rabbit_deamon.Stock_Meta_Que,msg_type='info',msg_ctt='更新:%s  %s'% (self.code_stock, p_name_stock))
            except:
                StockMetaInfo.objects.create(
                    name_stock=p_name_stock,
                    code_stock=self.code_stock,
                    market_stock = self.name_market,
                    market_sector_stock = self.market_sec_stock,
                    total_market_value=p_total_market_value,
                    total_circulation_value=p_total_circulation_value,
                    sector_stock=p_sector_stock,
                    ipo_date=str_ipo_date,
                    total_volume_stock = p_total_volume_stock,
                    total_circulation_stock=p_total_circulation_stock,
                    is_integrated = 0,
                    time_check = datetime.datetime.now(),
                    modify_time = datetime.datetime.now(),
                )                
                rabbit_deamon.send_msg_to_rabbit(que_name=rabbit_deamon.Stock_Meta_Que,msg_type='info',msg_ctt='新增:[%s] %s 上市日期:%s'% (self.code_stock, p_name_stock,str_ipo_date))

        except Exception as e:
            err_str = traceback.format_exc()
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s]:%s ->%s'% (self.code_stock, self.name_stock,err_str))


