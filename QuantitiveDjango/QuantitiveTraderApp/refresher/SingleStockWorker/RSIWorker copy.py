
#一个单独股票的处理流程
from StockFilterApp.refresher.SingleStockWorker.BaseStockWorker import BaseStockWorker
from StockFilterApp.models import StockRateRsiTbl,StockSZHisTransactionDailyHfqTbl,StockSHHisTransactionDailyHfqTbl
from StockFilterApp.util import rabbit_deamon
from django.db.utils import IntegrityError
import traceback
from django.db.models import Max
import pandas as pd
from StockFilterApp.filter_factory.Basic_Stock_Filter import StockFilterBasicDeamon 
from django.db.models import Q
import numpy as np

class RSIWorker(BaseStockWorker):
    def __init__(self,code_stock,name_stock,name_market,queue_name):
        super().__init__(code_stock,name_stock,name_market,queue_name)

    def record_rsi_into_db(self,src_df,span):
        src_df = src_df.fillna(-1)
        # 检查span是否合法
        if span not in self.rsi_col_map :
            raise ValueError(f"Invalid span value: {span}. Must be one of 6, 12, 24.")
        # 创建模型实例
        for index, row in src_df.iterrows():
            try:
                target_rec = StockRateRsiTbl.objects.filter(code_stock = row['code_stock'],date_cal = row['date_trans']).first()
                if target_rec is None:
                    stock_rate = StockRateRsiTbl(
                        code_stock = row['code_stock'],
                        date_cal = row['date_trans'],
                        **{self.avg_gain_col_map[span]: row['AvgGain']*100},  # 动态设置字段值
                        **{self.avg_loss_col_map[span]: row['AvgLoss']*100},  # 动态设置字段值
                        **{self.rsi_col_map[span]: row['RSI']*10000},  # 动态设置字段值
                    )
                    stock_rate.save()
                else:
                    exec(f"target_rec.{self.avg_gain_col_map[span]}=row['AvgGain']*100")
                    exec(f"target_rec.{self.avg_loss_col_map[span]}=row['AvgLoss']*100")
                    exec(f"target_rec.{self.rsi_col_map[span]}=row['RSI']*10000")
                    target_rec.save()
            except IntegrityError as e1:
                continue
            except Exception as e:
                err_str = traceback.format_exc()
                rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s] ->%s'% (self.code_stock,err_str))
 
    def cal_init_rsi(self,df_kline,span):
        try:
            # 'diff_amount' 'start_with','end_with',
            df_kline.drop(['id_trans','top_price','bottom_price','exchange_rate','diff_rate','vibration_rate','deal_sum','deal_volume'], axis=1, inplace=True)

            df_kline['positive'] = df_kline['diff_amount'].where(df_kline['diff_amount'] > 0, 0)
            df_kline['negative'] = df_kline['diff_amount'].where(df_kline['diff_amount'] < 0, 0).abs()
            positive_col = df_kline['diff_amount'].where(df_kline['diff_amount'] > 0, 0).values
            negitive_col = df_kline['diff_amount'].where(df_kline['diff_amount'] < 0, 0).abs().values

            df_kline.loc[1:(span+0),'AvgGain'] = df_kline.loc[1:(span+0),'positive'].rolling(window=span, min_periods=span).mean()
            df_kline.loc[1:(span+0),'AvgLoss'] = df_kline.loc[1:(span+0),'negative'].rolling(window=span, min_periods=span).mean()

            AvgGain = df_kline.loc[:,'AvgGain'].values
            AvgLoss = df_kline.loc[:,'AvgLoss'].values
            '''
            for i in range(span+1,df_kline.shape[0]):
                df_kline.loc[i,'AvgGain'] = (df_kline.loc[i-1,'AvgGain']*(span-1) +df_kline.loc[i,'positive'])/span
                df_kline.loc[i,'AvgLoss'] = (df_kline.loc[i-1,'AvgLoss']*(span-1) +df_kline.loc[i,'negative'])/span            
            '''
            for i in range(span+1,df_kline.shape[0]):
                AvgGain[i] = (AvgGain[i-1]*(span-1) +positive_col[i])/span
                AvgLoss[i] = (AvgLoss[i-1]*(span-1) +negitive_col[i])/span
            
            df_kline['AvgGain'] = AvgGain
            df_kline['AvgLoss'] = AvgLoss
            df_kline.loc[:,'RS'] = df_kline.loc[:,'AvgGain']/df_kline.loc[:,'AvgLoss']
            if df_kline.shape[0] <span :
                raise Exception(f'该股票上市还不到{span}天 不能计算RSI参数')
            df_kline.loc[:,'RSI'] = 100-100/(1+df_kline['RS'])
            return df_kline
        except KeyError as ke:
            err_str = traceback.format_exc()
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s] ->%s'% (self.code_stock,err_str))

    def cal_additional_rsi(self,df_kline,span,last_avg_gain,last_avg_loss):
        try:
            # 'diff_amount' 'start_with','end_with',
            df_kline.drop(['id_trans','top_price','bottom_price','exchange_rate','diff_rate','vibration_rate','deal_sum','deal_volume'], axis=1, inplace=True)
            df_kline['positive'] = df_kline['diff_amount'].where(df_kline['diff_amount'] > 0, 0)
            df_kline['negative'] = df_kline['diff_amount'].where(df_kline['diff_amount'] < 0, 0).abs()
            for i in range(0,df_kline.shape[0]):
                if i==0:
                    df_kline.loc[i,'AvgGain'] = (last_avg_gain*(span-1) +df_kline.loc[i,'positive'])/span
                    df_kline.loc[i,'AvgLoss'] = (last_avg_loss*(span-1) +df_kline.loc[i,'negative'])/span
                else:
                    df_kline.loc[i,'AvgGain'] = (df_kline.loc[i-1,'AvgGain']*(span-1) +df_kline.loc[i,'positive'])/span
                    df_kline.loc[i,'AvgLoss'] = (df_kline.loc[i-1,'AvgLoss']*(span-1) +df_kline.loc[i,'negative'])/span
            df_kline.loc[:,'RS'] = df_kline.loc[:,'AvgGain']/df_kline.loc[:,'AvgLoss']
            df_kline.loc[:,'RSI'] = 100-100/(1+df_kline['RS'])
            return df_kline
        except KeyError as ke:
            err_str = traceback.format_exc()
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s] ->%s'% (self.code_stock,err_str))


    def process_rsi(self,span):
        try:
            query = Q(**{f"{self.rsi_col_map[span]}__gt":0}) & Q(code_stock=self.code_stock)
            last_rsi_rec_date = StockRateRsiTbl.objects.filter(query).aggregate(last_date=Max('date_cal')).get('last_date')
            his_table = StockSZHisTransactionDailyHfqTbl
            if self.name_market=='上交所':
                his_table = StockSHHisTransactionDailyHfqTbl
            if last_rsi_rec_date is None:
                rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt='++++从头计算RSI(%d):[%s]:%s'% (span,self.code_stock, self.name_stock))
                queryset = his_table.objects.filter(code_stock=self.code_stock).order_by('date_trans')
                rec_list = list(queryset.values())
                stock_zh_a_hist_df = pd.DataFrame.from_dict(rec_list)
                result_df = self.cal_init_rsi(stock_zh_a_hist_df,span)
            else:
                enddate = StockFilterBasicDeamon.get_pervious_trade_date()
                if last_rsi_rec_date >= enddate:
                    #rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt='######计算结束KDJ:[%s]:【%s】 - %s'% (self.code_stock, self.name_stock,last_macd_rec_date))
                    return
                rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt='----计算RSI(%d):[%s]:%s---FROM:[%s]'% (span,self.code_stock, self.name_stock,last_rsi_rec_date))
                queryset = his_table.objects.filter(code_stock=self.code_stock,date_trans__gt = last_rsi_rec_date).order_by('-date_trans')
                rec_list = list(queryset.values())                
                rec_list.reverse()
                if len(rec_list)==0:
                    return
                stock_zh_a_hist_df = pd.DataFrame.from_dict(rec_list)
                last_rec = StockRateRsiTbl.objects.get(code_stock=self.code_stock,date_cal = last_rsi_rec_date)
                last_avg_gain,last_avg_loss = eval(f"last_rec.{self.avg_gain_col_map[span]}")/100,eval(f"last_rec.{self.avg_loss_col_map[span]}")/100
                result_df = self.cal_additional_rsi(stock_zh_a_hist_df,span,last_avg_gain,last_avg_loss)
                #result_df = result_df.iloc[span:]
            self.record_rsi_into_db(result_df,span)
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt='~~~~计算结束RSI(%d):[%s]:【%s】'% (span,self.code_stock, self.name_stock))
        except Exception as e:
            err_str = traceback.format_exc()
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s]:%s ->%s'% (self.code_stock, self.name_stock,err_str))

    def process_refresh(self):
        try:
            self.process_rsi(6)
            self.process_rsi(12)
            self.process_rsi(24)
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt='~~~~~~~~~~~~RSI:[%s]:【%s】 计算全部结束'% (self.code_stock, self.name_stock))
        except Exception as e:
            err_str = traceback.format_exc()
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s]:%s ->%s'% (self.code_stock, self.name_stock,err_str))


