
#一个单独股票的处理流程
from StockFilterApp.refresher.SingleStockWorker.BaseStockWorker import BaseStockWorker
from StockFilterApp.models import StockRateBollTbl,StockSZHisTransactionDailyHfqTbl,StockSHHisTransactionDailyHfqTbl
from StockFilterApp.util import rabbit_deamon
from django.db.utils import IntegrityError
import traceback
from django.db.models import Max
import pandas as pd
from StockFilterApp.filter_factory.Basic_Stock_Filter import StockFilterBasicDeamon 
from django.db.models import Q
from django.db import connection

class BOLLWorker(BaseStockWorker):
    def __init__(self,code_stock,name_stock,name_market,queue_name):
        super().__init__(code_stock,name_stock,name_market,queue_name)

    def record_boll_into_db(self,src_df,span):
        if src_df.shape[0] == 0:
            return
        src_df = src_df.fillna(-1)
        # 创建模型实例
        sql = ''
        for index, row in src_df.iterrows():
            try:
                '''
                stock_rate = StockRateBollTbl.objects.create (
                    code_stock = row['code_stock'],
                    date_cal = row['date_trans'],
                    span_boll = span,
                    mid_val = row['MID']*100,  # 动态设置字段值
                    upper_val = row['UPPER']*100,  # 动态设置字段值
                    lower_val = row['LOWER']*100,  # 动态设置字段值
                )                
                '''
                b_sql=f' insert into stock_rate_boll_tbl (code_stock,date_cal,span_boll,mid_val,upper_val,lower_val)'
                b_sql=f"{b_sql} values('{row['code_stock']}','{row['date_trans']}',{span},{row['MID']*100},{row['UPPER']*100},{row['LOWER']*100});\r\n"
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

    def cal_boll(self,df_kline,span):
        try:
            # 'diff_amount' 'start_with','end_with',
            df_kline.drop(['id_trans','top_price','bottom_price','exchange_rate','diff_rate','vibration_rate','deal_sum','deal_volume'], axis=1, inplace=True)
            if df_kline.shape[0] <span :
                raise Exception(f'该股票上市还不到{span}天 不能计算BOLL参数')
            df_kline.loc[:,'MID'] = df_kline.loc[:,'end_with'].rolling(window=span, min_periods=span).mean()
            df_kline['Std_Dev'] = df_kline['end_with'].rolling(window=20).std(ddof=0)
            df_kline['UPPER'] = df_kline['MID'] + 2* df_kline['Std_Dev'] 
            df_kline['LOWER'] = df_kline['MID'] - 2* df_kline['Std_Dev']
            return df_kline
        except KeyError as ke:
            err_str = traceback.format_exc()
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s] ->%s'% (self.code_stock,err_str))

    def process_boll(self,span):
        try:
            last_BOLL_rec_date = StockRateBollTbl.objects.filter(code_stock=self.code_stock).aggregate(last_date=Max('date_cal')).get('last_date')
            his_table = StockSZHisTransactionDailyHfqTbl
            if self.name_market=='上交所':
                his_table = StockSHHisTransactionDailyHfqTbl
            if last_BOLL_rec_date is None:
                rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt='     ++++从头BOLL(%d):[%s]:%s'% (span,self.code_stock, self.name_stock))
                queryset = his_table.objects.filter(code_stock=self.code_stock).order_by('date_trans')
                rec_list = list(queryset.values())
                stock_zh_a_hist_df = pd.DataFrame.from_dict(rec_list)
                result_df = self.cal_boll(stock_zh_a_hist_df,span)
            else:
                enddate = StockFilterBasicDeamon.get_pervious_trade_date()
                if last_BOLL_rec_date >= enddate:
                    return
                rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt='     ----开始BOLL(%d):[%s]:%s---FROM:[%s]'% (span,self.code_stock, self.name_stock,last_BOLL_rec_date))
                queryset = his_table.objects.filter(code_stock=self.code_stock,date_trans__gt = last_BOLL_rec_date).order_by('-date_trans')
                rec_list = list(queryset.values())                
                #继续把老的20条数据提出来为了
                extra_set = his_table.objects.filter(code_stock=self.code_stock,date_trans__lte = last_BOLL_rec_date).order_by('-date_trans')[0:span]
                rec_list_1 = list(extra_set.values())
                rec_list.extend(rec_list_1)
                rec_list.reverse()
                if len(rec_list)==0:
                    return
                stock_zh_a_hist_df = pd.DataFrame.from_dict(rec_list)
                result_df = self.cal_boll(stock_zh_a_hist_df,span)
                result_df = result_df.iloc[span:]

            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt=f'     ~~~~计算BOLL({span})-耗时-[{self.rec_moment()}]:[{self.code_stock}]:【{self.name_stock}】')
            self.record_boll_into_db(result_df,span)
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt=f'     ~~~~结束 BOLL({span}) 插入DB,耗时[{self.rec_moment()}]:[{self.code_stock}]:【{self.name_stock}】')
        except Exception as e:
            err_str = traceback.format_exc()
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s]:%s ->%s'% (self.code_stock, self.name_stock,err_str))

    def process_refresh(self):
        try:
            self.process_boll(20)
        except Exception as e:
            err_str = traceback.format_exc()
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s]:%s ->%s'% (self.code_stock, self.name_stock,err_str))


