from cgi import print_arguments
from ctypes import WinDLL
from datetime import datetime
from itertools import groupby
from operator import index
from tkinter import E
import traceback
import akshare as ak
import pandas as pd
import numpy as np
import os
# 导入模型
'''
last_closure_price = real_page.iloc[-1]['end_with']
price_max = real_page['top_price'].max()
price_min = real_page['bottom_price'].min()

rsv = (last_closure_price-price_min)*100/(price_max-price_min)
real_page['k_val'] = 0
real_page['d_val'] = 0
real_page['J_val'] = 0
for idx in range(0,real_page.shape[0]):
    print(real_page.loc[idx,'end_with'])
    if idx ==0 :
        real_page.loc[idx,'k_val']=2*initial_k_val/3 + rsv/3
        real_page.loc[idx,'d_val']=2*initial_k_val/3 + real_page.loc[idx]['k_val']/3
    else:
        real_page.loc[idx,'k_val']= 2*real_page.loc[idx-1]['k_val']/3 + rsv/3
        real_page.loc[idx,'d_val']= 2*real_page.loc[idx-1]['d_val']/3 + real_page.loc[idx]['k_val']/3

    real_page.loc[idx,'J_val'] = 3 * real_page.loc[idx]['k_val'] - 2 * real_page.loc[idx]['d_val']
    print('K:',real_page.loc[idx]['k_val'],' D:',real_page.loc[idx]['d_val'],' J:',real_page.loc[idx]['J_val'])


result = df.rolling(window=9, min_periods=9)

print(result)


window_size = 9
df_kline = pd.read_csv('D:/SVN-REPO/python-projects/ShareFilter/static/logs/buf.csv')
df_kline.drop(['exchange_rate','diff_amount','diff_rate','vibration_rate','deal_sum','deal_volume'], axis=1, inplace=True)
df_kline['end_with'] = df_kline['end_with']/100

df_kline.loc[:,'SMA_12'] = df_kline['end_with'].rolling(window=12, min_periods=1).mean()
df_kline.loc[:,'SMA_26'] = df_kline['end_with'].rolling(window=26, min_periods=1).mean()
df_kline.loc[11,'EMA_12'] = df_kline.loc[11,'SMA_12']
df_kline.loc[25,'EMA_26'] = df_kline.loc[25,'SMA_26']
df_kline['EMA_12'] = df_kline['EMA_12'].fillna(0)
for i in range(12,len(df_kline)):
    df_kline.loc[i:,'EMA_12'] = df_kline.loc[i-1,'EMA_12']*11/13 + df_kline.loc[i,'end_with']*2/13
df_kline['EMA_26'] = df_kline['EMA_26'].fillna(0)
for i in range(26,len(df_kline)):
    df_kline.loc[i:,'EMA_26'] = df_kline.loc[i-1,'EMA_26']*25/27 + df_kline.loc[i,'end_with']*2/27
df_kline['DIF'] = df_kline['EMA_12']  - df_kline['EMA_26']   # 差离值
df_kline['DEA'] = 0   
for i in range(25,len(df_kline)):
    df_kline.loc[i:,'DEA'] = df_kline.loc[i-1,'DEA']*8/10 + df_kline.loc[i,'DIF']*2/10
df_kline['BAR_MACD'] = 2*(df_kline['DIF']-df_kline['DEA'])

#df_kline = ak.stock_zh_a_hist(symbol='600110', period="daily", start_date='20250101', end_date='20250401',adjust="hfq",timeout=300) 

print(df_kline.tail(30))
'''

import django
import sys
sys.path.append('D:/SVN-REPO/python-projects/ShareFilter/Pickup_Share_Filter/Stock_Filter_Django')
from django.conf import settings
# 设置环境变量，指定 Django 项目的设置模块
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Stock_Filter_Project.settings')
# 初始化 Django
django.setup()

from StockFilterApp.models import StockRateKdjTbl,StockRateMacdTbl
from django.db.models import Max, Count
from django.db import connection
from StockFilterApp.refresher.SingleStockWorker.ROCWorker import ROCWorker
from StockFilterApp.util import rabbit_deamon
import pandas as pd

cci_worker = ROCWorker('600645','中源协和','上交所',rabbit_deamon.Sh_Trans_Hfq_Log_Que)
cci_worker.process_refresh()


def calculate_asi(df, af=0.01):
    """
    计算累积摆动指数 (ASI)
    
    参数:
        df (pd.DataFrame): 包含股票 OHLC 数据的 DataFrame
        af (float): 加速因子 (默认 0.01)
        
    返回:
        list: ASI 值列表
    """
    # 初始化存储列
    asi = [df.Close[0]]  # 首日 ASI 初始化为收盘价
    si = [0]             # 首日 SI 初始化为 0
    af_list = []         # 加速因子记录
    
    for i in range(1, len(df)):
        # 获取当前价格数据
        curr_high = df.High[i]
        curr_low = df.Low[i]
        prev_close = df.Close[i-1]
        curr_close = df.Close[i]
        
        # 计算当日波动分量 (SI)
        high_prev_diff = curr_high - prev_close  # 最高价与前收盘价差
        low_prev_diff = curr_low - prev_close    # 最低价与前收盘价差
        high_low_diff = curr_high - curr_low     # 当日价格波幅
        
        # 确定主要波动方向
        if high_prev_diff > low_prev_diff and high_prev_diff > 0:
            today_si = high_prev_diff
        elif low_prev_diff > high_prev_diff and low_prev_diff > 0:
            today_si = low_prev_diff
        else:
            today_si = high_low_diff
        
        # 更新加速因子
        if today_si != si[-1]:  # 当波动方向变化时
            af_list.append(af)
        else:
            af_list.append(0)
        
        # 确保加速因子递增不超过前值+af
        if len(af_list) > 1 and af_list[-1] != af_list[-2]:
            af_list[-1] = min(af_list[-1], af_list[-2] + af)
        
        # 累积计算 ASI
        current_af = af_list[-1]
        prev_asi = asi[-1]
        asi.append(prev_asi + current_af * today_si)
        si.append(today_si)
    
    return asi

def cal_rsi():
    df_date = [283.46,280.69,285.48,294.08,293.90,299.92,301.15,284.45,294.09,302.77,301.97,306.85,305.02,301.06,291.97,284.18,286.48,284.54,276.82,284.49,275.01,279.07,277.85,278.85,283.76,291.72,284.73,291.82,296.74,291.13]
    span = 14

    df_kline = pd.DataFrame(df_date, columns=['close_with'])
    df_kline['sftd_close'] = df_kline.shift(1)['close_with']
    df_kline['diff'] = df_kline['close_with'] - df_kline['sftd_close']
    df_kline['positive'] = df_kline['diff'].where(df_kline['diff'] > 0, 0)
    df_kline['negative'] = df_kline['diff'].where(df_kline['diff'] < 0, 0).abs()

    df_kline.loc[1:span,'AvgGain'] = df_kline.loc[1:span,'positive'].rolling(window=span, min_periods=span).mean()
    df_kline.loc[1:span,'AvgLoss'] = df_kline.loc[1:span,'negative'].rolling(window=span, min_periods=span).mean()

    for i in range(span+1,df_kline.shape[0]):
        df_kline.loc[i,'AvgGain'] = (df_kline.loc[i-1,'AvgGain']*(span-1) +df_kline.loc[i,'positive'])/span
        df_kline.loc[i,'AvgLoss'] = (df_kline.loc[i-1,'AvgLoss']*(span-1) +df_kline.loc[i,'negative'])/span

    df_kline.loc[:,'RS'] = df_kline.loc[:,'AvgGain']/df_kline.loc[:,'AvgLoss']
    # df_kline.loc[:,'RS'] = df_kline['positive'].rolling(window=span, min_periods=1).sum()/df_kline['negative'].rolling(window=span, min_periods=1).sum().abs()

    if df_kline.shape[0] <span :
        raise Exception(f'该股票上市还不到{span}天 不能计算RSI参数')
    df_kline.loc[:,'RSI'] = 100-100/(1+df_kline['RS'])
    print(df_kline)

'''
sql = "select count(buffer.code_share) as date_count,latest_date from (SELECT DISTINCT `stock_sh_his_transaction_daily`.`code_stock` as code_share , MAX(`stock_sh_his_transaction_daily`.`date_trans`) AS `latest_date` FROM `stock_sh_his_transaction_daily` GROUP BY `stock_sh_his_transaction_daily`.`code_stock` ORDER BY null) as buffer group by latest_date"
    
    # 执行 SQL
with connection.cursor() as cursor:
    cursor.execute(sql)
    results = cursor.fetchall()  # 获取所有结果
        
    # 处理结果（返回元组列表）
for row in results:
    date_count, latest_date = row
    print(f"最新日期: {latest_date},日期: {date_count}")


date_group_counts = latest_dates.values('latest_date').annotate(code_stock_count=Count('code_stock'))
for item in date_group_counts:
    print(f"date_trans: {item['latest_date']}, code_stock_count: {item['code_stock_count']}")
result = subquery.values('latest_date').annotate(
    stock_count=Count('code_stock')
).order_by('latest_date')
print(result)
'''
