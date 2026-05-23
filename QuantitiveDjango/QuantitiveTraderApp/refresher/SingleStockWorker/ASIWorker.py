
#一个单独股票的处理流程
from StockFilterApp.refresher.SingleStockWorker.BaseStockWorker import BaseStockWorker
from StockFilterApp.models import StockRateAsiTbl,StockSZHisTransactionDailyHfqTbl,StockSHHisTransactionDailyHfqTbl
from StockFilterApp.util import rabbit_deamon
from django.db.utils import IntegrityError
import traceback
from django.db.models import Max
import pandas as pd
from StockFilterApp.filter_factory.Basic_Stock_Filter import StockFilterBasicDeamon 
import numpy as np

class ASIWorker(BaseStockWorker):
    def __init__(self,code_stock,name_stock,name_market,queue_name):
        super().__init__(code_stock,name_stock,name_market,queue_name)

    def record_ASI_into_db(self,src_df,span):
        src_df = src_df.fillna(-1)
        # 创建模型实例
        for index, row in src_df.iterrows():
            try:
                stock_rate = StockRateAsiTbl.objects.create (
                    code_stock = row['code_stock'],
                    date_cal = row['date_trans'],
                    span_asi = span,
                    asi = row['ASI']*100,  # 动态设置字段值
                    asit = row['ASIT']*100,  # 动态设置字段值
                )
            except IntegrityError as e1:
                continue
            except Exception as e:
                err_str = traceback.format_exc()
                rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s] ->%s'% (self.code_stock,err_str))
 
    def cal_asi(self,df_kline,span):
        try:
            # 'diff_amount' 'start_with','end_with','top_price','bottom_price','deal_sum','deal_volume'
            df_kline.drop(['id_trans','exchange_rate','diff_rate','vibration_rate'], axis=1, inplace=True)
            df_kline['start_with'] = df_kline['start_with']/100
            df_kline['end_with'] = df_kline['end_with']/100
            df_kline['top_price'] = df_kline['top_price']/100
            df_kline['bottom_price'] = df_kline['bottom_price']/100
            df_kline['diff_amount'] = df_kline['diff_amount']/100
            print(df_kline.head(50))
            print("-----------------------------------------------------------------------------------")


            df_kline['last_start_with'] = df_kline['start_with'].shift(1)
            df_kline['last_close_with'] = df_kline['end_with'].shift(1)
            df_kline['last_bottom_price'] = df_kline['bottom_price'].shift(1)
            df_kline['last_deal_volume'] = df_kline['deal_volume'].shift(1)

            df_kline['A_VAL'] = (df_kline['top_price'] - df_kline['last_close_with']).abs().astype(float)
            df_kline['B_VAL'] = (df_kline['bottom_price'] - df_kline['last_close_with']).abs().astype(float)
            df_kline['C_VAL'] = (df_kline['top_price'] - df_kline['last_bottom_price']).abs().astype(float)
            df_kline['D_VAL'] = (df_kline['last_close_with'] - df_kline['last_start_with']).abs().astype(float)

            df_kline['E_VAL'] = df_kline['end_with'] - df_kline['last_close_with'].astype(float)
            df_kline['F_VAL'] = df_kline['end_with'] - df_kline['start_with'].astype(float)
            df_kline['G_VAL'] = df_kline['last_close_with'] - df_kline['last_start_with'].astype(float)

            df_kline['X_VAL'] = df_kline['E_VAL'] +df_kline['F_VAL'] /2+df_kline['G_VAL'].astype(float)

            df_kline['K_VAL'] = df_kline[['A_VAL', 'B_VAL']].max(axis=1)  # axis=1 表示按行取最大值


            def calculate_r(row):
                row = pd.to_numeric(row, errors='coerce')
                if row[['A_VAL', 'B_VAL', 'C_VAL']].idxmax() == 'A_VAL':
                    return row['A_VAL'] + row['B_VAL']/2+row['D_VAL']/4
                elif row[['A_VAL', 'B_VAL', 'C_VAL']].idxmax() == 'B_VAL':
                    return row['B_VAL'] + row['A_VAL']/2+row['D_VAL']/4
                else:
                    return row['C_VAL'] + row['D_VAL']/4
            df_kline.loc[1:,'R_VAL'] = df_kline.loc[1:,].apply(calculate_r,axis=1)

            df_kline['SI_VAL'] = 50 * df_kline['X_VAL'] / df_kline['R_VAL'] * df_kline['K_VAL'] / 3

            df_kline['ASI_VAL'] = df_kline['SI_VAL'].cumsum()

            #df_kline.loc[(df_kline['diff_amount'] > 0) & (df_kline['diff_deal_volume'] > 0), 'ASIT'] = df_kline['diff_amount'] * df_kline['Delta_V']
            print(df_kline.head(50))

            if df_kline.shape[0] <span :
                raise Exception(f'该股票上市还不到{span}天 不能计算ASI参数')
            return df_kline
        except KeyError as ke:
            err_str = traceback.format_exc()
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s] ->%s'% (self.code_stock,err_str))

    def process_asi(self,span):
        try:
            last_ASI_rec_date = StockRateAsiTbl.objects.filter(code_stock=self.code_stock).aggregate(last_date=Max('date_cal')).get('last_date')
            his_table = StockSZHisTransactionDailyHfqTbl
            if self.name_market=='上交所':
                his_table = StockSHHisTransactionDailyHfqTbl
            if last_ASI_rec_date is None:
                rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt='++++从头计算ASI(%d):[%s]:%s'% (span,self.code_stock, self.name_stock))
                queryset = his_table.objects.filter(code_stock=self.code_stock).order_by('date_trans')
                rec_list = list(queryset.values())
                stock_zh_a_hist_df = pd.DataFrame.from_dict(rec_list)
                result_df = self.cal_asi(stock_zh_a_hist_df,span)
            else:
                enddate = StockFilterBasicDeamon.get_pervious_trade_date()
                if last_ASI_rec_date >= enddate:
                    return
                rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt='----计算ASI(%d):[%s]:%s---FROM:[%s]'% (span,self.code_stock, self.name_stock,last_ASI_rec_date))
                queryset = his_table.objects.filter(code_stock=self.code_stock,date_trans__gt = last_ASI_rec_date).order_by('-date_trans')
                rec_list = list(queryset.values())                
                #继续把老的20条数据提出来为了
                extra_set = his_table.objects.filter(code_stock=self.code_stock,date_trans__lte = last_ASI_rec_date).order_by('-date_trans')[0:span]
                rec_list_1 = list(extra_set.values())
                rec_list.extend(rec_list_1)
                rec_list.reverse()
                if len(rec_list)==0:
                    return
                stock_zh_a_hist_df = pd.DataFrame.from_dict(rec_list)
                result_df = self.cal_asi(stock_zh_a_hist_df,span)
                result_df = result_df.iloc[span:]
            self.record_ASI_into_db(result_df,span)
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt='~~~~计算结束ASI(%d):[%s]:【%s】'% (span,self.code_stock, self.name_stock))
        except Exception as e:
            err_str = traceback.format_exc()
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s]:%s ->%s'% (self.code_stock, self.name_stock,err_str))

    def process_refresh(self):
        try:
            self.process_asi(6)
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt='~~~~~~~~~~~~ASI:[%s]:【%s】 计算全部结束'% (self.code_stock, self.name_stock))
        except Exception as e:
            err_str = traceback.format_exc()
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s]:%s ->%s'% (self.code_stock, self.name_stock,err_str))


