
#一个单独股票的处理流程
from StockFilterApp.refresher.SingleStockWorker.BaseStockWorker import BaseStockWorker
from StockFilterApp.models import StockRateObvTbl,StockSZHisTransactionDailyHfqTbl,StockSHHisTransactionDailyHfqTbl
from StockFilterApp.util import rabbit_deamon
from django.db.utils import IntegrityError
import traceback
from django.db.models import Max
import pandas as pd
from StockFilterApp.filter_factory.Basic_Stock_Filter import StockFilterBasicDeamon 
from django.db import connection

class OBVWorker(BaseStockWorker):
    def __init__(self,code_stock,name_stock,name_market,queue_name):
        super().__init__(code_stock,name_stock,name_market,queue_name)

    def record_obv_into_db(self,src_df):
        if src_df.shape[0] == 0:
            return
        src_df = src_df.fillna(-1)
        sql = ''
        for index, row in src_df.iterrows():
            try:
                b_sql=f' insert into stock_rate_obv_tbl (code_stock,date_cal,obv_val,maobv_val)'
                b_sql=f"{b_sql} values('{row['code_stock']}','{row['date_trans']}',{row['OBV']},{row['MAOBV_30']});\r\n"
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

    def cal_obv_init(self,df_kline,span):
        try:
            # 'diff_amount' 'start_with','end_with','top_price','bottom_price','deal_sum','deal_volume'
            if df_kline.shape[0] < span :
                raise Exception(f'该股票上市还不到{span}天 不能计算OBV参数')
            # 假设df包含CLOSE（收盘价）和VOL（成交量）列
            df_kline['last_end'] = df_kline['end_with'].shift(1)  # 累加OBV
            df_kline.loc[0,'last_end']=df_kline.loc[0,'end_with']
            df_kline['VA'] = df_kline['deal_volume'].where(df_kline['end_with'] > df_kline['end_with'].shift(1), -df_kline['deal_volume'])  # 计算VA列
            #df_kline['VA1'] = df_kline['VA'].where(df_kline['end_with'] == df_kline['last_end'], 0)  # 计算VA列
            df_kline.loc[df_kline['end_with'] == df_kline['last_end'], 'VA'] = 0
            df_kline['OBV'] = df_kline['VA'].cumsum()  # 累加OBV
            span = 30
            df_kline['MAOBV_30'] = df_kline['OBV'].rolling(window=span,min_periods=span).mean()  # 计算30日移动平均线            return df_kline
            #df_kline['日期'] = df_kline['date_trans']  # 累加OBV
            return df_kline
        except KeyError as ke:
            err_str = traceback.format_exc()
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s] ->%s'% (self.code_stock,err_str))

    def cal_obv_add(self,df_kline,span):
        try:
            # 'diff_amount' 'start_with','end_with','top_price','bottom_price','deal_sum','deal_volume'
            his_recs = list(StockRateObvTbl.objects.filter(code_stock=self.code_stock).order_by('-date_cal')[0:span])

            df_kline['VA'] = 0
            df_kline['OBV'] = 0
            for idx  in range(len(his_recs)) :
                buf_r = his_recs[len(his_recs)-idx-1]
                df_kline.loc[idx,'OBV'] =  buf_r.obv_val

            # print(df_kline)
            # 假设df包含CLOSE（收盘价）和VOL（成交量）列
            df_kline['last_end'] = df_kline['end_with'].shift(1)  # 累加OBV
            df_kline.loc[0,'last_end']=df_kline.loc[0,'end_with']
            df_kline['VA'] = df_kline['deal_volume'].where(df_kline['end_with'] > df_kline['end_with'].shift(1), -df_kline['deal_volume'])  # 计算VA列
            df_kline.loc[df_kline['end_with'] == df_kline['last_end'], 'VA'] = 0
            for index in range(len(his_recs),(df_kline.shape[0])):
                df_kline.loc[index,'OBV'] = df_kline.loc[index-1,'OBV']+df_kline.loc[index,'VA']    

            span = 30
            df_kline['MAOBV_30'] = df_kline['OBV'].rolling(window=span,min_periods=span).mean()  # 计算30日移动平均线            return df_kline
            #df_kline['日期'] = df_kline['date_trans']  # 累加OBV
            print(df_kline)
            return df_kline
        except KeyError as ke:
            err_str = traceback.format_exc()
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s] ->%s'% (self.code_stock,err_str))


    def process_obv(self,span):
        try:
            last_BIAS_rec_date = StockRateObvTbl.objects.filter(code_stock=self.code_stock).aggregate(last_date=Max('date_cal')).get('last_date')
            his_table = StockSZHisTransactionDailyHfqTbl
            if self.name_market=='上交所':
                his_table = StockSHHisTransactionDailyHfqTbl
            if last_BIAS_rec_date is None:
                rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt='     ++++从头OBV(%d):[%s]:%s'% (span,self.code_stock, self.name_stock))
                queryset = his_table.objects.filter(code_stock=self.code_stock).order_by('date_trans')
                rec_list = list(queryset.values())
                stock_zh_a_hist_df = pd.DataFrame.from_dict(rec_list)
                result_df = self.cal_obv_init(stock_zh_a_hist_df,span)
            else:
                enddate = StockFilterBasicDeamon.get_pervious_trade_date()
                if last_BIAS_rec_date >= enddate:
                    return
                rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt='     ----计算OBV(%d):[%s]:%s---FROM:[%s]'% (span,self.code_stock, self.name_stock,last_BIAS_rec_date))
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
                result_df = self.cal_obv_add(stock_zh_a_hist_df,span)
                result_df = result_df.iloc[span:]

            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt=f'     ~~~~计算 OBV({span})-耗时-[{self.rec_moment()}]:[{self.code_stock}]:【{self.name_stock}】')
            self.record_obv_into_db(result_df)
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt=f'     ~~~~结束 OBV({span})插入DB,耗时[{self.rec_moment()}]:[{self.code_stock}]:【{self.name_stock}】')

        except Exception as e:
            err_str = traceback.format_exc()
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s]:%s ->%s'% (self.code_stock, self.name_stock,err_str))

    def process_refresh(self):
        try:
            self.process_obv(30)
        except Exception as e:
            err_str = traceback.format_exc()
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s]:%s ->%s'% (self.code_stock, self.name_stock,err_str))


