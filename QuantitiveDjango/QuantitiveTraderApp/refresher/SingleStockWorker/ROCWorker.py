
#一个单独股票的处理流程
from StockFilterApp.refresher.SingleStockWorker.BaseStockWorker import BaseStockWorker
from StockFilterApp.models import StockRateRocTbl,StockSZHisTransactionDailyHfqTbl,StockSHHisTransactionDailyHfqTbl
from StockFilterApp.util import rabbit_deamon
from django.db.utils import IntegrityError
import traceback
from django.db.models import Max
import pandas as pd
from StockFilterApp.filter_factory.Basic_Stock_Filter import StockFilterBasicDeamon 
import numpy as np
from django.db import connection

class ROCWorker(BaseStockWorker):
    def __init__(self,code_stock,name_stock,name_market,queue_name):
        super().__init__(code_stock,name_stock,name_market,queue_name)

    def record_vr_into_db(self,src_df):
        if src_df.shape[0] == 0:
            return
        src_df = src_df.fillna(-1)
        sql = ''
        for index, row in src_df.iterrows():
            try:
                '''
    roc_6_val = models.IntegerField(default=0)
    ma_3_roc_6_val = models.IntegerField(default=0)
    roc_12_val = models.IntegerField(default=0)
    ma_6_roc_12_val = models.IntegerField(default=0)
    roc_25_val = models.IntegerField(default=0)
    ma_12_roc_25_val = models.IntegerField(default=0)

                '''

                b_sql=f' insert into stock_rate_roc_tbl (code_stock,date_cal,roc_6_val,ma_3_roc_6_val,roc_12_val,ma_6_roc_12_val,roc_25_val,ma_12_roc_25_val)'
                b_sql=f"{b_sql} values('{row['code_stock']}','{row['date_trans']}',{row['roc_6']*100},{row['ma_3_roc_6']*100},{row['roc_12']*100},{row['ma_6_roc_12']*100},{row['roc_25']*100},{row['ma_12_roc_25']*100});\r\n"
                sql = f"{sql} {b_sql}"
            except Exception as e:
                err_str = traceback.format_exc()
                rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s] ->%s'% (self.code_stock,err_str))
        try:
            with connection.cursor() as cursor:
                cursor.execute(sql)
        except Exception as e:
            err_str = traceback.format_exc()
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s] ->%s'% (self.code_stock,err_str))
 
    def cal_roc(self,df_kline,span):
        try:
            # 'diff_amount' 'start_with','end_with','top_price','bottom_price','deal_sum','deal_volume'
            if df_kline.shape[0] < 25 :
                raise Exception(f'该股票上市还不到{span}天 不能计算VR参数')

            df_kline.drop(['id_trans','exchange_rate','diff_rate','vibration_rate'], axis=1, inplace=True)

            spans =[6,12,25]
            for b_span in spans:
                df_kline[f'roc_{b_span}'] = (df_kline['end_with']-df_kline['end_with'].shift(b_span))*100/df_kline['end_with'].shift(b_span)
                df_kline.loc[:,f'ma_{int(b_span/2)}_roc_{b_span}'] = df_kline[f'roc_{b_span}'].rolling(window=int(b_span/2), min_periods=int(b_span/2)).mean()

            #df_kline['VR_24_VAL'] = (df_kline['AVS_24']+df_kline['CVS_24']/2)/(df_kline['BVS_24']+df_kline['CVS_24']/2)
            #df_kline['VR_26_VAL'] = (df_kline['AVS_26']+df_kline['CVS_26']/2)/(df_kline['BVS_26']+df_kline['CVS_26']/2)
            return df_kline
        except KeyError as ke:
            err_str = traceback.format_exc()
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s] ->%s'% (self.code_stock,err_str))

    def process_roc(self):
        try:
            span = 25
            last_BIAS_rec_date = StockRateRocTbl.objects.filter(code_stock=self.code_stock).aggregate(last_date=Max('date_cal')).get('last_date')
            his_table = StockSZHisTransactionDailyHfqTbl
            if self.name_market=='上交所':
                his_table = StockSHHisTransactionDailyHfqTbl
            if last_BIAS_rec_date is None:
                rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt='     ++++从头ROC:[%s]:%s'% (self.code_stock, self.name_stock))
                queryset = his_table.objects.filter(code_stock=self.code_stock).order_by('date_trans')
                rec_list = list(queryset.values())
                stock_zh_a_hist_df = pd.DataFrame.from_dict(rec_list)
                result_df = self.cal_roc(stock_zh_a_hist_df,span)
            else:
                enddate = StockFilterBasicDeamon.get_pervious_trade_date()
                if last_BIAS_rec_date >= enddate:
                    return
                rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt='     ----计算ROC:[%s]:%s---FROM:[%s]'% (self.code_stock, self.name_stock,last_BIAS_rec_date))
                queryset = his_table.objects.filter(code_stock=self.code_stock,date_trans__gt = last_BIAS_rec_date).order_by('-date_trans')
                rec_list = list(queryset.values())                
                #继续把老的20条数据提出来为了
                extra_set = his_table.objects.filter(code_stock=self.code_stock,date_trans__lte = last_BIAS_rec_date).order_by('-date_trans')[0:span]
                rec_list_1 = list(extra_set.values())
                rec_list.extend(rec_list_1)
                rec_list.reverse()
                if len(rec_list)==0:
                    return
                stock_zh_a_hist_df = pd.DataFrame.from_dict(rec_list)
                result_df = self.cal_roc(stock_zh_a_hist_df,span)
                result_df = result_df.iloc[span:]

            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt=f'     ~~~~计算 ROC({span})-耗时-[{self.rec_moment()}]:[{self.code_stock}]:【{self.name_stock}】')
            self.record_vr_into_db(result_df)
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt=f'     ~~~~结束 ROC({span}) 插入DB,耗时[{self.rec_moment()}]:[{self.code_stock}]:【{self.name_stock}】')

        except Exception as e:
            err_str = traceback.format_exc()
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s]:%s ->%s'% (self.code_stock, self.name_stock,err_str))

    def process_refresh(self):
        try:
            self.process_roc()
        except Exception as e:
            err_str = traceback.format_exc()
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s]:%s ->%s'% (self.code_stock, self.name_stock,err_str))


