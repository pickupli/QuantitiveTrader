
#一个单独股票的处理流程
import pstats
from StockFilterApp.refresher.SingleStockWorker.BaseStockWorker import BaseStockWorker
from StockFilterApp.models import StockRateRsiTbl,StockSZHisTransactionDailyHfqTbl,StockSHHisTransactionDailyHfqTbl
from StockFilterApp.util import rabbit_deamon
from django.db.utils import IntegrityError
import traceback
from django.db.models import Max
import pandas as pd
from StockFilterApp.filter_factory.Basic_Stock_Filter import StockFilterBasicDeamon 
from django.db.models import Q
from django.db import connection

class RSIWorker(BaseStockWorker):
    def __init__(self,code_stock,name_stock,name_market,queue_name):
        super().__init__(code_stock,name_stock,name_market,queue_name)

    def record_rsi_into_db(self,src_df):
        if src_df.shape[0] == 0:
            return

        src_df = src_df.fillna(-1)
        '''
        code_stock = models.CharField(max_length=100)
        date_cal = models.DateField()
        avg_gain_6 = models.BigIntegerField(default=0)
        avg_gain_12 = models.BigIntegerField(default=0)
        avg_gain_24 = models.BigIntegerField(default=0)
        avg_loss_6 = models.BigIntegerField(default=0)
        avg_loss_12 = models.BigIntegerField(default=0)
        avg_loss_24 = models.BigIntegerField(default=0)
        rsi_6_val = models.BigIntegerField(default=0)
        rsi_12_val = models.BigIntegerField(default=0)
        rsi_24_val = models.BigIntegerField(default=0)
        
        '''
        sql = ''
        for index, row in src_df.iterrows():
            try:
                b_sql=f' insert into stock_rate_rsi_tbl (code_stock,date_cal,avg_gain_6,avg_gain_12,avg_gain_24,avg_loss_6,avg_loss_12,avg_loss_24,rsi_6_val,rsi_12_val,rsi_24_val)'
                b_sql=f"{b_sql} values('{row['code_stock']}','{row['date_trans']}',{row['AvgGain_6']*100},{row['AvgGain_12']*100},{row['AvgGain_24']*100},{row['AvgLoss_6']*100},{row['AvgLoss_12']*100},{row['AvgLoss_24']*100},{row['RSI_6']*10000},{row['RSI_12']*10000},{row['RSI_24']*10000});\r\n"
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
 
    def cal_init_rsi(self,df_kline,span):
        try:
            # 'diff_amount' 'start_with','end_with',
            try:
                df_kline.drop(['id_trans','top_price','bottom_price','exchange_rate','diff_rate','vibration_rate','deal_sum','deal_volume'], axis=1, inplace=True)
            except:
                pass
            df_kline['positive'] = df_kline['diff_amount'].where(df_kline['diff_amount'] > 0, 0)
            df_kline['negative'] = df_kline['diff_amount'].where(df_kline['diff_amount'] < 0, 0).abs()
            positive_col = df_kline['diff_amount'].where(df_kline['diff_amount'] > 0, 0).values
            negitive_col = df_kline['diff_amount'].where(df_kline['diff_amount'] < 0, 0).abs().values
            
            avg_g_col_name = f'AvgGain_{span}'
            avg_l_col_name = f'AvgLoss_{span}'
            df_kline.loc[1:(span+0),avg_g_col_name] = df_kline.loc[1:(span+0),'positive'].rolling(window=span, min_periods=span).mean()
            df_kline.loc[1:(span+0),avg_l_col_name] = df_kline.loc[1:(span+0),'negative'].rolling(window=span, min_periods=span).mean()

            AvgGain = df_kline.loc[:,avg_g_col_name].values
            AvgLoss = df_kline.loc[:,avg_l_col_name].values

            for i in range(span+1,df_kline.shape[0]):
                AvgGain[i] = (AvgGain[i-1]*(span-1) +positive_col[i])/span
                AvgLoss[i] = (AvgLoss[i-1]*(span-1) +negitive_col[i])/span
            
            df_kline[avg_g_col_name] = AvgGain
            df_kline[avg_l_col_name] = AvgLoss
            df_kline.loc[:,'RS'] = df_kline.loc[:,avg_g_col_name]/df_kline.loc[:,avg_l_col_name]
            if df_kline.shape[0] <span :
                raise Exception(f'该股票上市还不到{span}天 不能计算RSI参数')
            df_kline.loc[:,f'RSI_{span}'] = 100-100/(1+df_kline['RS'])
            return df_kline
        except KeyError as ke:
            err_str = traceback.format_exc()
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s] ->%s'% (self.code_stock,err_str))

    def cal_additional_rsi(self,df_kline,span,last_avg_gain,last_avg_loss):
        try:
            # 'diff_amount' 'start_with','end_with',
            try:
                df_kline.drop(['id_trans','top_price','bottom_price','exchange_rate','diff_rate','vibration_rate','deal_sum','deal_volume'], axis=1, inplace=True)
            except:
                pass

            df_kline['positive'] = df_kline['diff_amount'].where(df_kline['diff_amount'] > 0, 0)
            df_kline['negative'] = df_kline['diff_amount'].where(df_kline['diff_amount'] < 0, 0).abs()

            avg_g_col_name = f'AvgGain_{span}'
            avg_l_col_name = f'AvgLoss_{span}'
            for i in range(0,df_kline.shape[0]):
                if i==0:
                    df_kline.loc[i,avg_g_col_name] = (last_avg_gain*(span-1) +df_kline.loc[i,'positive'])/span
                    df_kline.loc[i,avg_l_col_name] = (last_avg_loss*(span-1) +df_kline.loc[i,'negative'])/span
                else:
                    df_kline.loc[i,avg_g_col_name] = (df_kline.loc[i-1,avg_g_col_name]*(span-1) +df_kline.loc[i,'positive'])/span
                    df_kline.loc[i,avg_l_col_name] = (df_kline.loc[i-1,avg_l_col_name]*(span-1) +df_kline.loc[i,'negative'])/span
            df_kline.loc[:,'RS'] = df_kline.loc[:,avg_g_col_name]/df_kline.loc[:,avg_l_col_name]
            df_kline.loc[:,f'RSI_{span}'] = 100-100/(1+df_kline['RS'])
            return df_kline
        except KeyError as ke:
            err_str = traceback.format_exc()
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s] ->%s'% (self.code_stock,err_str))


    def process_rsi(self):
        try:
            #Q(**{f"{self.rsi_col_map[span]}__gt":0}) & 
            query = Q(code_stock=self.code_stock)
            last_rsi_rec_date = StockRateRsiTbl.objects.filter(query).aggregate(last_date=Max('date_cal')).get('last_date')
            his_table = StockSZHisTransactionDailyHfqTbl
            if self.name_market=='上交所':
                his_table = StockSHHisTransactionDailyHfqTbl
            if last_rsi_rec_date is None:
                rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt='     ++++从头RSI:[%s]:%s'% (self.code_stock, self.name_stock))
                queryset = his_table.objects.filter(code_stock=self.code_stock).order_by('date_trans')
                rec_list = list(queryset.values())
                stock_zh_a_hist_df = pd.DataFrame.from_dict(rec_list)
                result_df = self.cal_init_rsi(stock_zh_a_hist_df,6)
                result_df = self.cal_init_rsi(result_df,12)
                result_df = self.cal_init_rsi(stock_zh_a_hist_df,24)
            else:
                enddate = StockFilterBasicDeamon.get_pervious_trade_date()
                if last_rsi_rec_date >= enddate:
                    #rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt='######计算结束KDJ:[%s]:【%s】 - %s'% (self.code_stock, self.name_stock,last_macd_rec_date))
                    return
                rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt='     ----计算RSI:[%s]:%s---FROM:[%s]'% (self.code_stock, self.name_stock,last_rsi_rec_date))
                queryset = his_table.objects.filter(code_stock=self.code_stock,date_trans__gt = last_rsi_rec_date).order_by('-date_trans')
                rec_list = list(queryset.values())                
                rec_list.reverse()
                if len(rec_list)==0:
                    return
                stock_zh_a_hist_df = pd.DataFrame.from_dict(rec_list)
                last_rec = StockRateRsiTbl.objects.get(code_stock=self.code_stock,date_cal = last_rsi_rec_date)
                result_df = self.cal_additional_rsi(stock_zh_a_hist_df,6,last_rec.avg_gain_6,last_rec.avg_loss_6)
                result_df = self.cal_additional_rsi(result_df,12,last_rec.avg_gain_12,last_rec.avg_loss_12)
                result_df = self.cal_additional_rsi(result_df,24,last_rec.avg_gain_24,last_rec.avg_loss_24)

            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt=f'     ~~~~计算 RSI-耗时:[{self.rec_moment()}]:[{self.code_stock}]:【{self.name_stock}】')
            self.record_rsi_into_db(result_df)
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt=f'     ~~~~结束 RSI插入DB,耗时[{self.rec_moment()}]:[{self.code_stock}]:【{self.name_stock}】')
        except Exception as e:
            err_str = traceback.format_exc()
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s]:%s ->%s'% (self.code_stock, self.name_stock,err_str))

    def process_refresh(self):
        try:
            self.process_rsi()
        except Exception as e:
            err_str = traceback.format_exc()
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s]:%s ->%s'% (self.code_stock, self.name_stock,err_str))


