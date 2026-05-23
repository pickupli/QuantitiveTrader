
#一个单独股票的处理流程
from StockFilterApp.refresher.SingleStockWorker.BaseStockWorker import BaseStockWorker
from StockFilterApp.models import StockRateBiasTbl,StockSZHisTransactionDailyHfqTbl,StockSHHisTransactionDailyHfqTbl
from StockFilterApp.util import rabbit_deamon
from django.db.utils import IntegrityError
import traceback
from django.db.models import Max
import pandas as pd
from StockFilterApp.filter_factory.Basic_Stock_Filter import StockFilterBasicDeamon 
from django.db import connection

class BIASWorker(BaseStockWorker):
    def __init__(self,code_stock,name_stock,name_market,queue_name):
        super().__init__(code_stock,name_stock,name_market,queue_name)

    def record_bias_into_db(self,src_df):
        if src_df.shape[0] == 0:
            return
        src_df = src_df.fillna(-1)
        sql = ''
        for index, row in src_df.iterrows():
            try:
                b_sql=f' insert into stock_rate_bias_tbl (code_stock,date_cal,bias_6_val,bias_12_val,bias_24_val)'
                b_sql=f"{b_sql} values('{row['code_stock']}','{row['date_trans']}',{row['BIAS_6']*100},{row['BIAS_12']*100},{row['BIAS_24']*100});\r\n"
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
 
    def cal_bias(self,df_kline,span):
        try:
            # 'diff_amount' 'start_with','end_with','top_price','bottom_price','deal_sum','deal_volume'
            df_kline.drop(['id_trans','exchange_rate','diff_rate','vibration_rate'], axis=1, inplace=True)

            df_kline.loc[:,'SMA_6'] = df_kline.loc[:,'end_with'].rolling(window=6, min_periods=6).mean()
            df_kline.loc[:,'BIAS_6'] = (df_kline.loc[:,'end_with']-df_kline.loc[:,'SMA_6'])*100/df_kline.loc[:,'SMA_6']

            df_kline.loc[:,'SMA_12'] = df_kline.loc[:,'end_with'].rolling(window=12, min_periods=12).mean()
            df_kline.loc[:,'BIAS_12'] = (df_kline.loc[:,'end_with']-df_kline.loc[:,'SMA_12'])*100/df_kline.loc[:,'SMA_12']

            df_kline.loc[:,'SMA_24'] = df_kline.loc[:,'end_with'].rolling(window=24, min_periods=24).mean()
            df_kline.loc[:,'BIAS_24'] = (df_kline.loc[:,'end_with']-df_kline.loc[:,'SMA_24'])*100/df_kline.loc[:,'SMA_24']

            if df_kline.shape[0] <span :
                raise Exception(f'该股票上市还不到{span}天 不能计算BIAS参数')
            return df_kline
        except KeyError as ke:
            err_str = traceback.format_exc()
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s] ->%s'% (self.code_stock,err_str))

    def process_bias(self,span):
        try:
            last_BIAS_rec_date = StockRateBiasTbl.objects.filter(code_stock=self.code_stock).aggregate(last_date=Max('date_cal')).get('last_date')
            his_table = StockSZHisTransactionDailyHfqTbl
            if self.name_market=='上交所':
                his_table = StockSHHisTransactionDailyHfqTbl
            if last_BIAS_rec_date is None:
                rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt='     ++++从头BIAS(%d):[%s]:%s'% (span,self.code_stock, self.name_stock))
                queryset = his_table.objects.filter(code_stock=self.code_stock).order_by('date_trans')
                rec_list = list(queryset.values())
                stock_zh_a_hist_df = pd.DataFrame.from_dict(rec_list)
                result_df = self.cal_bias(stock_zh_a_hist_df,span)
            else:
                enddate = StockFilterBasicDeamon.get_pervious_trade_date()
                if last_BIAS_rec_date >= enddate:
                    return
                rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt='     ----计算BIAS(%d):[%s]:%s---FROM:[%s]'% (span,self.code_stock, self.name_stock,last_BIAS_rec_date))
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
                result_df = self.cal_bias(stock_zh_a_hist_df,span)
                result_df = result_df.iloc[span:]
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt=f'     ~~~~计算BIAS({span})-耗时-[{self.rec_moment()}]:[{self.code_stock}]:【{self.name_stock}】')
            self.record_bias_into_db(result_df)
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt=f'     ~~~~结束 BIAS({span}) 插入DB,耗时[{self.rec_moment()}]:[{self.code_stock}]:【{self.name_stock}】')
        except Exception as e:
            err_str = traceback.format_exc()
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s]:%s ->%s'% (self.code_stock, self.name_stock,err_str))

    def process_refresh(self):
        try:
            self.process_bias(24)
        except Exception as e:
            err_str = traceback.format_exc()
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s]:%s ->%s'% (self.code_stock, self.name_stock,err_str))


