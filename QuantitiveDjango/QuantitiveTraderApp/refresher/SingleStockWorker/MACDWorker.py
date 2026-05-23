
#一个单独股票的处理流程
from StockFilterApp.refresher.SingleStockWorker.BaseStockWorker import BaseStockWorker
from StockFilterApp.models import StockRateMacdTbl,StockSZHisTransactionDailyHfqTbl,StockSHHisTransactionDailyHfqTbl
from StockFilterApp.util import rabbit_deamon
from django.db.utils import IntegrityError
import traceback
from django.db.models import Max
import pandas as pd
from StockFilterApp.filter_factory.Basic_Stock_Filter import StockFilterBasicDeamon 
from django.db import connection

class MacdWorker(BaseStockWorker):
    def __init__(self,code_stock,name_stock,name_market,queue_name):
        super().__init__(code_stock,name_stock,name_market,queue_name)

    def record_macd_into_db(self,src_df):
        if src_df.shape[0] == 0:
            return
        sql = ''
        for index, row in src_df.iterrows():
            try:
                b_sql=f' insert into stock_rate_macd_tbl (code_stock,date_cal,span_macd,sma_12,sma_26,ema_12,ema_26,dif_val,dea_val,bar_macd)'
                b_sql=f"{b_sql} values('{row['code_stock']}','{row['date_trans']}',{12},{row['SMA_12']*10000},{row['SMA_26']*10000},{row['EMA_12']*10000},{row['EMA_26']*10000},{row['DIF']*10000},{row['DEA']*10000},{row['BAR_MACD']*10000});\r\n"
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
 
    def cal_macd(self,df_kline):
        try:
            df_kline.drop(['exchange_rate','diff_amount','diff_rate','vibration_rate','deal_sum','deal_volume'], axis=1, inplace=True)
            df_kline['end_with'] = df_kline['end_with']/100
            df_kline.loc[:,'SMA_12'] = df_kline['end_with'].rolling(window=12, min_periods=1).mean()
            df_kline.loc[:,'SMA_26'] = df_kline['end_with'].rolling(window=26, min_periods=1).mean()
            if df_kline.shape[0] <26 :
                raise Exception('该股票上市还不到26天 不能计算MACD 参数')
            df_kline.loc[11,'EMA_12'] = df_kline.loc[11,'SMA_12']
            df_kline.loc[25,'EMA_26'] = df_kline.loc[25,'SMA_26']
            df_kline['EMA_12'] = df_kline['EMA_12'].fillna(0)
            df_kline['EMA_12'] = df_kline['EMA_12'].astype(float)
            df_kline['EMA_26'] = df_kline['EMA_26'].astype(float)
            for i in range(12,len(df_kline)):
                df_kline.loc[i:,'EMA_12'] = df_kline.loc[i-1,'EMA_12']*11/13 + df_kline.loc[i,'end_with']*2/13
            df_kline['EMA_26'] = df_kline['EMA_26'].fillna(0)
            for i in range(26,len(df_kline)):
                df_kline.loc[i:,'EMA_26'] = df_kline.loc[i-1,'EMA_26']*25/27 + df_kline.loc[i,'end_with']*2/27
            df_kline['DIF'] = df_kline['EMA_12']  - df_kline['EMA_26']   # 差离值
            df_kline['DEA'] = 0 
            df_kline['DEA'] = df_kline['DEA'].astype(float) 
            for i in range(25,len(df_kline)):
                df_kline.loc[i:,'DEA'] = df_kline.loc[i-1,'DEA']*8/10 + df_kline.loc[i,'DIF']*2/10
            df_kline['BAR_MACD'] = 2*(df_kline['DIF']-df_kline['DEA'])
            # 设置日期列为索引
            return df_kline
        except KeyError as ke:
            err_str = traceback.format_exc()
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='    错误:[%s] ->%s'% (self.code_stock,err_str))

    def process_refresh(self):
        try:
            last_macd_rec_date = StockRateMacdTbl.objects.filter(code_stock = self.code_stock).aggregate(last_date=Max('date_cal')).get('last_date')
            his_table = StockSZHisTransactionDailyHfqTbl
            if self.name_market=='上交所':
                his_table = StockSHHisTransactionDailyHfqTbl
            if last_macd_rec_date is None:
                rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt='     ++++从头MACD:[%s]:%s'% (self.code_stock, self.name_stock))
                queryset = his_table.objects.filter(code_stock=self.code_stock).order_by('date_trans')
                rec_list = list(queryset.values())
                stock_zh_a_hist_df = pd.DataFrame.from_dict(rec_list)
                result_df = self.cal_macd(stock_zh_a_hist_df)
            else:
                enddate = StockFilterBasicDeamon.get_pervious_trade_date()
                if last_macd_rec_date >= enddate:
                    #rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt='######计算结束KDJ:[%s]:【%s】 - %s'% (self.code_stock, self.name_stock,last_macd_rec_date))
                    return
                rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt='     ----计算MACD:[%s]:%s---FROM:[%s]'% (self.code_stock, self.name_stock,last_macd_rec_date))
                queryset = his_table.objects.filter(code_stock=self.code_stock,date_trans__gt = last_macd_rec_date).order_by('-date_trans')
                rec_list = list(queryset.values())
                # 继续把老的26条数据提出来为了
                extra_set = his_table.objects.filter(code_stock=self.code_stock,date_trans__lte = last_macd_rec_date).order_by('-date_trans')[0:26]
                rec_list_1 = list(extra_set.values())
                rec_list.extend(rec_list_1)
                rec_list.reverse()
                stock_zh_a_hist_df = pd.DataFrame.from_dict(rec_list)
                result_df = self.cal_macd(stock_zh_a_hist_df)
                result_df = result_df.iloc[26:]

            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt=f'     ~~~~计算 MACD-耗时-[{self.rec_moment()}]:[{self.code_stock}]:【{self.name_stock}】')
            self.record_macd_into_db(result_df)
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt=f'     ~~~~结束 MACD插入DB,耗时[{self.rec_moment()}]:[{self.code_stock}]:【{self.name_stock}】')

        except Exception as e:
            err_str = traceback.format_exc()
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s]:%s ->%s'% (self.code_stock, self.name_stock,err_str))


