
#一个单独股票的处理流程
from StockFilterApp.refresher.SingleStockWorker.BaseStockWorker import BaseStockWorker
from StockFilterApp.models import StockRateCciTbl,StockSZHisTransactionDailyHfqTbl,StockSHHisTransactionDailyHfqTbl
from StockFilterApp.util import rabbit_deamon
from django.db.utils import IntegrityError
import traceback
from django.db.models import Max
import pandas as pd
from StockFilterApp.filter_factory.Basic_Stock_Filter import StockFilterBasicDeamon 
from django.db import connection

class CCIWorker(BaseStockWorker):
    def __init__(self,code_stock,name_stock,name_market,queue_name):
        super().__init__(code_stock,name_stock,name_market,queue_name)

    def record_vr_into_db(self,src_df):
        if src_df.shape[0] == 0:
            return
        src_df = src_df.fillna(-1)
        sql = ''
        for index, row in src_df.iterrows():
            try:
                b_sql=f' insert into stock_rate_cci_tbl (code_stock,date_cal,cci_10_val,cci_14_val,cci_20_val,cci_50_val,cci_100_val)'
                b_sql=f"{b_sql} values('{row['code_stock']}','{row['date_trans']}',{row['CCI_10']*100},{row['CCI_14']*100},{row['CCI_20']*100},{row['CCI_50']*100},{row['CCI_100']*100});\r\n"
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

    def cal_cci(self,df_kline,span):
        try:
            # 'diff_amount' 'start_with','end_with','top_price','bottom_price','deal_sum','deal_volume'
            spans = [10,14,20,50,100]
            if df_kline.shape[0] < 100 :
                raise Exception(f'该股票上市还不到{span}天 不能计算CCI参数')

            df_kline.drop(['id_trans','exchange_rate','diff_rate','vibration_rate'], axis=1, inplace=True)
            df_kline['top_price'] = df_kline['top_price'] /100
            df_kline['bottom_price'] = df_kline['bottom_price'] /100
            df_kline['end_with'] = df_kline['end_with'] /100

            df_kline['TP'] = (df_kline['top_price']+df_kline['bottom_price']+df_kline['end_with']) /3
            for buf_s in spans:
                SMA_N = f'SMA_TP_{buf_s}'
                MD_N = f'MD_TP_{buf_s}' 
                CCI_N = f'CCI_{buf_s}'

                df_kline.loc[:,SMA_N] = df_kline.loc[:,'TP'].rolling(window=buf_s, min_periods=buf_s).mean()
                df_kline.loc[:,MD_N] = df_kline.loc[:,'TP'].rolling(window=buf_s, min_periods=buf_s).apply(lambda x: abs(x - x.mean()).mean())
                df_kline[CCI_N] = (df_kline['TP']-df_kline[SMA_N]) /(0.015*df_kline[MD_N])

            #print(df_kline.head(50))
            return df_kline
        except KeyError as ke:
            err_str = traceback.format_exc()
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s] ->%s'% (self.code_stock,err_str))

    def process_cci(self,span):
        try:
            last_BIAS_rec_date = StockRateCciTbl.objects.filter(code_stock=self.code_stock).aggregate(last_date=Max('date_cal')).get('last_date')
            his_table = StockSZHisTransactionDailyHfqTbl
            if self.name_market=='上交所':
                his_table = StockSHHisTransactionDailyHfqTbl
            if last_BIAS_rec_date is None:
                rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt='     ++++从头CCI(%d):[%s]:%s'% (span,self.code_stock, self.name_stock))
                queryset = his_table.objects.filter(code_stock=self.code_stock).order_by('date_trans')
                rec_list = list(queryset.values())
                stock_zh_a_hist_df = pd.DataFrame.from_dict(rec_list)
                result_df = self.cal_cci(stock_zh_a_hist_df,span)
            else:
                enddate = StockFilterBasicDeamon.get_pervious_trade_date()
                if last_BIAS_rec_date >= enddate:
                    return
                rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt='     ----计算CCI(%d):[%s]:%s---FROM:[%s]'% (span,self.code_stock, self.name_stock,last_BIAS_rec_date))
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
                result_df = self.cal_cci(stock_zh_a_hist_df,span)
                result_df = result_df.iloc[span:]
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt=f'     ~~~~计算 CCI({span})-耗时-[{self.rec_moment()}]:[{self.code_stock}]:【{self.name_stock}】')
            self.record_vr_into_db(result_df)
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt=f'     ~~~~结束 CCI({span}) 插入DB,耗时[{self.rec_moment()}]:[{self.code_stock}]:【{self.name_stock}】')
        except Exception as e:
            err_str = traceback.format_exc()
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s]:%s ->%s'% (self.code_stock, self.name_stock,err_str))

    def process_refresh(self):
        try:
            self.process_cci(100)
        except Exception as e:
            err_str = traceback.format_exc()
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s]:%s ->%s'% (self.code_stock, self.name_stock,err_str))


