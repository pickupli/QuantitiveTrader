
#一个单独股票的处理流程
from StockFilterApp.refresher.SingleStockWorker.BaseStockWorker import BaseStockWorker
from StockFilterApp.models import StockRateKdjTbl,StockSZHisTransactionDailyHfqTbl,StockSHHisTransactionDailyHfqTbl
from StockFilterApp.util import rabbit_deamon
from django.db.utils import IntegrityError
import traceback
from django.db.models import Max
import pandas as pd
import numpy as np
from StockFilterApp.filter_factory.Basic_Stock_Filter import StockFilterBasicDeamon 
from django.db import connection

class KDJWorker(BaseStockWorker):
    def __init__(self,code_stock,name_stock,name_market,queue_name):
        super().__init__(code_stock,name_stock,name_market,queue_name)

    def record_kdj_into_db(self,src_df,kdj_span):
        src_df = src_df.fillna(-1)
        if src_df.shape[0] == 0:
            return
        sql = ''
        for index, row in src_df.iterrows():
            try:
                rsv_val = 50 if row['rsv'] is None else row['rsv']
                b_sql=f' insert into stock_rate_kdj_tbl (code_stock,date_cal,span_kdj,rsv_kdj,k_val,d_val,j_val)'
                b_sql=f"{b_sql} values('{row['code_stock']}','{row['date_trans']}',{kdj_span},{rsv_val*10000},{row['kdj_k']*10000},{row['kdj_d']*10000},{row['kdj_j']*10000});\r\n"
                sql = f"{sql} {b_sql}"
            except Exception as e:
                err_str = traceback.format_exc()
                rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s] ->%s'% (self.code_stock,err_str))
        try:
            with connection.cursor() as cursor:
                cursor.execute(sql)
        except Exception as e:
            err_str = traceback.format_exc()
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s] ->%s \r\n %s'% (self.code_stock,err_str,sql))
 
    def cal_kdj(self,df_kline,window_size):
        try:
            # 使用 pandas dataframe 的rolling方法获得过去9个交易日最高价和最低价（最低可以取一个交易日）
            df_kline.loc[:,'min9_l'] = df_kline['bottom_price'].rolling(window=window_size, min_periods=1).min()
            df_kline.loc[:,'max9_h'] = df_kline['top_price'].rolling(window=window_size, min_periods=1).max()
            df_kline.loc[:,'rsv'] =  np.where(df_kline['max9_h'] - df_kline['min9_l'] == 0, 50, (df_kline['end_with'] - df_kline['min9_l']) * 100.0 / (df_kline['max9_h'] - df_kline['min9_l'])) #(df_kline['end_with'] - df_kline['min9_l']) * 100.0 / (df_kline['max9_h'] - df_kline['min9_l']) 
            
            # 如果将方法套用到全A全历史上的公司，会有上市当日没交易的情况
            # k/d/j 初始值直接使用 rsv 的值
            df_kline['kdj_k'] = 50
            df_kline['kdj_d'] = 50
            df_kline['kdj_j'] = df_kline['rsv'][0]
            # 从第2个交易日开始计算后续的kdj         
            #当日和下一日的数据因为 行倒叙的问题 反了。
            #df_kline = df_kline.fillna(0)
            df_kline['kdj_k'] = df_kline['kdj_k'].astype(float)
            df_kline['kdj_d'] = df_kline['kdj_d'].astype(float)
            df_kline['kdj_j'] = df_kline['kdj_j'].astype(float)
            for i in range(0,len(df_kline)):
                if i ==0 :
                    df_kline.at[i, 'kdj_k'] = 27.27 # 2.0 / 3.0 * 50 + 1.0 / 3.0 * df_kline.at[i, 'rsv']
                    df_kline.at[i, 'kdj_d'] = 27.27 # 2.0 / 3.0 * 50 + 1.0 / 3.0 * df_kline.at[i, 'kdj_k']
                    df_kline.at[i, 'kdj_j'] = 27.27 # 3.0 * df_kline.at[i, 'kdj_k'] - 2.0 * df_kline.at[i, 'kdj_d']
                else:
                    df_kline.at[i, 'kdj_k'] = 2.0 / 3.0 * df_kline.at[i - 1, 'kdj_k'] + 1.0 / 3.0 * df_kline.at[i, 'rsv']
                    df_kline.at[i, 'kdj_d'] = 2.0 / 3.0 * df_kline.at[i - 1, 'kdj_d'] + 1.0 / 3.0 * df_kline.at[i, 'kdj_k']
                    df_kline.at[i, 'kdj_j'] = 3.0 * df_kline.at[i, 'kdj_k'] - 2.0 * df_kline.at[i, 'kdj_d']
                    #if  pd.isna(df_kline.at[i, 'kdj_k']) or pd.isna(df_kline.at[i, 'kdj_d']) or pd.isna(df_kline.at[i, 'kdj_j']):
                    #    pass;
            # 删除一些无用的列
            # df_kline.drop(['股票代码', '开盘', '收盘', '最高', '最低', '成交量', '成交额', '振幅', '涨跌幅', '涨跌额', '换手率'], axis=1, inplace=True)
            df_kline['date_trans'] = pd.to_datetime(df_kline['date_trans'])
            # 设置日期列为索引
            return df_kline
        except KeyError as ke:
            pass

    def process_refresh(self):
        try:
            window_size = 9
            last_kdj_rec_date = StockRateKdjTbl.objects.filter(code_stock = self.code_stock).aggregate(last_date=Max('date_cal')).get('last_date')
            his_table = StockSZHisTransactionDailyHfqTbl
            if self.name_market=='上交所':
                his_table = StockSHHisTransactionDailyHfqTbl
            if last_kdj_rec_date is None:
                rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt='     ++++从头计算KDJ:[%s]:%s'% (self.code_stock, self.name_stock))
                queryset = his_table.objects.filter(code_stock=self.code_stock).order_by('date_trans')
                rec_list = list(queryset.values())
                stock_zh_a_hist_df = pd.DataFrame.from_dict(rec_list)
                result_df = self.cal_kdj(stock_zh_a_hist_df,window_size)
            else:
                enddate = StockFilterBasicDeamon.get_pervious_trade_date()
                if last_kdj_rec_date >= enddate:
                    # rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt='######计算结束KDJ:[%s]:【%s】 - %s'% (self.code_stock, self.name_stock,last_kdj_rec_date))
                    return
                rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt='     ----开始 KDJ:[%s]:%s---FROM:[%s]'% (self.code_stock, self.name_stock,last_kdj_rec_date))
                queryset = his_table.objects.filter(code_stock=self.code_stock,date_trans__gt = last_kdj_rec_date).order_by('-date_trans')
                rec_list = list(queryset.values())
                # 继续把老的9条数据提出来为了
                extra_set = his_table.objects.filter(code_stock=self.code_stock,date_trans__lte = last_kdj_rec_date).order_by('-date_trans')[0:window_size]
                rec_list_1 = list(extra_set.values())
                rec_list.extend(rec_list_1)
                rec_list.reverse()
                stock_zh_a_hist_df = pd.DataFrame.from_dict(rec_list)
                result_df = self.cal_kdj(stock_zh_a_hist_df,window_size)
                result_df = result_df.iloc[9:]

            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt=f'     ~~~~计算 KDJ-耗时-[{self.rec_moment()}]:[{self.code_stock}]:【{self.name_stock}】')
            self.record_kdj_into_db(result_df,window_size)
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt=f'     ~~~~结束 KDJ插入DB,耗时[{self.rec_moment()}]:[{self.code_stock}]:【{self.name_stock}】')
        except Exception as e:
            err_str = traceback.format_exc()
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s]:%s ->%s'% (self.code_stock, self.name_stock,err_str))


