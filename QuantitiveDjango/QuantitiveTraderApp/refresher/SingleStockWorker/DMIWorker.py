
#一个单独股票的处理流程
from StockFilterApp.refresher.SingleStockWorker.BaseStockWorker import BaseStockWorker
from StockFilterApp.models import StockRateDmiTbl,StockSZHisTransactionDailyHfqTbl,StockSHHisTransactionDailyHfqTbl
from StockFilterApp.util import rabbit_deamon
from django.db.utils import IntegrityError
import traceback
from django.db.models import Max
import pandas as pd
from StockFilterApp.filter_factory.Basic_Stock_Filter import StockFilterBasicDeamon 
import numpy as np

class DMIWorker(BaseStockWorker):
    def __init__(self,code_stock,name_stock,name_market,queue_name):
        super().__init__(code_stock,name_stock,name_market,queue_name)

    def record_dmi_into_db(self,src_df):
        src_df = src_df.fillna(-1)
        # 创建模型实例
        for index, row in src_df.iterrows():
            try:
                stock_rate = StockRateDmiTbl.objects.create (
                    code_stock = row['code_stock'],
                    date_cal = row['date_trans'],
                    vr_24_val = row['VR_24_VAL']*10000,  # 动态设置字段值
                    vr_26_val = row['VR_26_VAL']*10000,  # 动态设置字段值
                )
            except IntegrityError as e1:
                continue
            except Exception as e:
                err_str = traceback.format_exc()
                rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s] ->%s'% (self.code_stock,err_str))
 
    def cal_dmi(self,df_kline):
        try:

            span = 14
            if df_kline.shape[0] <span :
                raise Exception(f'该股票上市还不到{span}天 不能计算VR参数')
            
            # 'diff_amount' 'start_with','end_with','top_price','bottom_price','deal_sum','deal_volume'
            df_kline.drop(['id_trans','exchange_rate','diff_rate','vibration_rate'], axis=1, inplace=True)
            df_kline['last_end_with'] = df_kline['end_with'].shift(1)
            df_kline['last_top_price'] = df_kline['top_price'].shift(1)
            df_kline['last_bottom_price'] = df_kline['bottom_price'].shift(1)

            df_kline['tr_a'] = df_kline['top_price']-df_kline['bottom_price']
            df_kline['tr_b'] = (df_kline['bottom_price']-df_kline['last_end_with']).abs()
            df_kline['tr_c'] = (df_kline['top_price']-df_kline['last_end_with']).abs()
            df_kline['TR_VAL'] = df_kline[['tr_a', 'tr_b', 'tr_c']].max(axis=1)  # axis=1 表示按行取最大值


            df_kline['+DM'] = (df_kline['top_price']-df_kline['last_top_price']).clip(lower=0)
            df_kline['-DM'] = (df_kline['last_bottom_price']-df_kline['bottom_price']).clip(lower=0)

            df_kline.loc[df_kline['+DM'] < df_kline['-DM'], '+DM'] = 0
            df_kline.loc[df_kline['-DM'] < df_kline['+DM'], '-DM'] = 0             


            print(df_kline.head(20))
            alpha = 1/(span+0)
            df_kline['TR_14'] = df_kline['TR_VAL'].ewm(alpha=alpha, adjust=False).mean()
            df_kline['+DM_14'] = df_kline['+DM'].ewm(alpha=alpha, adjust=False).mean()
            df_kline['-DM_14'] = df_kline['-DM'].ewm(alpha=alpha, adjust=False).mean()

            #df_kline.loc[:,'+DMS_14'] = df_kline.loc[:,'+DM'].ewm(alpha=alpha, adjust=False).mean()
            #df_kline.loc[:,'-DMS_14'] = df_kline.loc[:,'-DM'].ewm(alpha=alpha, adjust=False).mean()
            #df_kline.loc[:,'TR_VAL_14'] = df_kline.loc[:,'TR_VAL'].ewm(alpha=alpha, adjust=False).mean()


            df_kline['+DI'] = df_kline['+DM_14']*100/df_kline['TR_14']
            df_kline['-DI'] = df_kline['-DM_14']*100/df_kline['TR_14']
            df_kline['DX'] = (df_kline['+DI'] - df_kline['-DI']).abs() / (df_kline['+DI'] + df_kline['-DI']) * 100

            df_kline['ADX'] = df_kline['DX'].rolling(window=span).mean()

            '''
            df_kline[:,'tr_a'] = df_kline.loc[:,'up_volume']
            df_kline['down_volume'] = np.where(df_kline['diff_amount'] < 0, df_kline['deal_volume'], 0)
            df_kline['flat_volume'] = np.where(df_kline['diff_amount'] == 0, df_kline['deal_volume'], 0)

            df_kline.loc[:,'AVS_24'] = df_kline.loc[:,'up_volume'].rolling(window=24, min_periods=24).sum()
            '''
            print(df_kline.head(20))

            return df_kline
        except KeyError as ke:
            err_str = traceback.format_exc()
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s] ->%s'% (self.code_stock,err_str))

    def process_dmi(self,span):
        try:
            last_BIAS_rec_date = StockRateDmiTbl.objects.filter(code_stock=self.code_stock).aggregate(last_date=Max('date_cal')).get('last_date')
            his_table = StockSZHisTransactionDailyHfqTbl
            if self.name_market=='上交所':
                his_table = StockSHHisTransactionDailyHfqTbl
            if last_BIAS_rec_date is None:
                rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt='++++从头计算DMI(%d):[%s]:%s'% (span,self.code_stock, self.name_stock))
                queryset = his_table.objects.filter(code_stock=self.code_stock).order_by('date_trans')
                rec_list = list(queryset.values())
                stock_zh_a_hist_df = pd.DataFrame.from_dict(rec_list)
                #result_df = self.cal_dmi(stock_zh_a_hist_df)
                result_df = calculate_DMI(stock_zh_a_hist_df)
            else:
                enddate = StockFilterBasicDeamon.get_pervious_trade_date()
                if last_BIAS_rec_date >= enddate:
                    return
                rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt='----计算DMI(%d):[%s]:%s---FROM:[%s]'% (span,self.code_stock, self.name_stock,last_BIAS_rec_date))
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
                result_df = self.cal_dmi(stock_zh_a_hist_df,span)
                result_df = result_df.iloc[span:]
            self.record_dmi_into_db(result_df)
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt='~~~~计算结束DMI(%d):[%s]:【%s】'% (span,self.code_stock, self.name_stock))
        except Exception as e:
            err_str = traceback.format_exc()
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s]:%s ->%s'% (self.code_stock, self.name_stock,err_str))

    def process_refresh(self):
        try:
            self.process_dmi(26)
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='info',msg_ctt='~~~~~~~~~~~~DMI:[%s]:【%s】 计算全部结束'% (self.code_stock, self.name_stock))
        except Exception as e:
            err_str = traceback.format_exc()
            rabbit_deamon.send_msg_to_rabbit(que_name=self.queue_name,msg_type='error',msg_ctt='错误:[%s]:%s ->%s'% (self.code_stock, self.name_stock,err_str))


def calculate_DMI(df, period=14):
    """
    计算 DMI 指标（+DI、-DI、ADX）
    
    参数：
    df : DataFrame
        包含 OHLCV 数据的 DataFrame，需要包含以下列：
        ['date_trans', 'top_price', 'bottom_price', 'end_with']
    period : int, 默认 14
        计算周期（通常为 14 天）

    返回：
    DataFrame : 原始数据新增 +DI、-DI、ADX 三列
    """
    # 确保按日期排序
    #df = df.sort_values('date_trans').reset_index(drop=True)
    df['start_with'] = df['start_with'].astype(float)/100
    df['end_with'] = df['end_with'].astype(float)/100
    df['top_price'] = df['top_price'].astype(float)/100
    df['bottom_price'] = df['bottom_price'].astype(float)/100
    
    # 计算真实波幅 TR
    df['prev_end'] = df['end_with'].shift(1)
    df['TR_high_low'] = df['top_price'] - df['bottom_price']
    df['TR_high_prev'] = abs(df['top_price'] - df['prev_end'])
    df['TR_low_prev'] = abs(df['bottom_price'] - df['prev_end'])
    df['TR'] = df[['TR_high_low', 'TR_high_prev', 'TR_low_prev']].max(axis=1)
    
    # 计算方向运动 +DM 和 -DM
    df['up_move'] = df['top_price'] - df['top_price'].shift(1)
    df['down_move'] = df['bottom_price'].shift(1) - df['bottom_price']
    
    df['+DM'] = 0
    df['-DM'] = 0
    
    # 判断条件
    cond1 = (df['up_move'] > df['down_move']) & (df['up_move'] > 0)
    cond2 = (df['down_move'] > df['up_move']) & (df['down_move'] > 0)
    
    df.loc[cond1, '+DM'] = df.loc[cond1, 'up_move']
    df.loc[cond2, '-DM'] = df.loc[cond2, 'down_move']
    
    # 计算平滑后的 TR、+DM、-DM
    df['TR_smooth'] = df['TR'].ewm(alpha=1/period, adjust=False).mean()
    df['+DM_smooth'] = df['+DM'].ewm(alpha=1/period, adjust=False).mean()
    df['-DM_smooth'] = df['-DM'].ewm(alpha=1/period, adjust=False).mean()
    
    # 计算 +DI 和 -DI
    df['+DI'] = (df['+DM_smooth'] / df['TR_smooth']) * 100
    df['-DI'] = (df['-DM_smooth'] / df['TR_smooth']) * 100
    
    # 计算 ADX
    df['DX'] = (abs(df['+DI'] - df['-DI']) / (df['+DI'] + df['-DI'])) * 100
    df['ADX'] = df['DX'].ewm(alpha=1/period, adjust=False).mean()
    
    # 清理中间列
    df = df.drop(['prev_end', 'TR_high_low', 'TR_high_prev', 'TR_low_prev',
                  'TR', 'up_move', 'down_move', '+DM', '-DM', 
                  'TR_smooth', '+DM_smooth', '-DM_smooth', 'DX'], axis=1)

    print(df.tail(50))
    
    return df

# 使用示例
# 假设您的 DataFrame 名为 stock_df
# stock_df = pd.read_csv(...)  # 加载数据
# stock_df = calculate_DMI(stock_df)
# print(stock_df[['date_trans', '+DI', '-DI', 'ADX']].tail())