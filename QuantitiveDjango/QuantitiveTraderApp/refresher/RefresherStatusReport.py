from typing import Dict
from StockFilterApp.models import StockSHHisTransactionDailyTbl,StockSZHisTransactionDailyTbl,StockSHHisTransactionDailyHfqTbl,StockSZHisTransactionDailyHfqTbl,StockRateKdjTbl,StockRateMacdTbl,StockMetaInfo
from django.db.models import Max, Count
from django.db import connection

his_tbl_list = [StockSHHisTransactionDailyTbl,StockSHHisTransactionDailyHfqTbl,StockSZHisTransactionDailyTbl,StockSZHisTransactionDailyHfqTbl]
his_tbl_name_list  = [ buf_t._meta.db_table for buf_t in his_tbl_list]
his_tbl_cname_list = ['沪市不复权','沪市后复权','深市不复权','深市后复权']


def Get_Trans_His_Daily_Report() -> list:
    rtn_list = []

    def get_daily_report_by_tbl(tbl_name):
        sh_his_list =[]
        sql = (f"select count(buffer.code_share) as date_count,latest_date from " 
                    f"(SELECT DISTINCT `{tbl_name}`.`code_stock` as code_share , MAX(`{tbl_name}`.`date_trans`) AS `latest_date` FROM `{tbl_name}` GROUP BY `{tbl_name}`.`code_stock` ORDER BY latest_date) as buffer group by latest_date order by latest_date desc"
                )
        # 执行 SQL
        with connection.cursor() as cursor:
            cursor.execute(sql)
            results = cursor.fetchall()  # 获取所有结果            
        # 处理结果（返回元组列表）
        for row in results:
            date_count, latest_date = row
            sh_his_list.append({"latest_date": latest_date,'stock_count':date_count})
        return sh_his_list
    rtn_list = [{'name':his_tbl_cname_list[i],'tbl_name':his_tbl_name_list[i],'list':get_daily_report_by_tbl(his_tbl_name_list[i])} for i in range(len(his_tbl_name_list))]
    return rtn_list

cal_tbl_list  = [StockRateKdjTbl,StockRateMacdTbl]
cal_tbl_name_list  = [ buf_t._meta.db_table for buf_t in cal_tbl_list]
cal_tbl_cname_list = ['KDJ参数','MACD参数']

#读取各种需要计算的参数的最新日期统计数据
def Get_Calculated_Rate_Daily_Report() -> list:
    rtn_list = []
    def get_daily_report_by_tbl(tbl_name):
        sh_his_list =[]
        sql = (f"select count(buffer.code_share) as date_count,latest_date from " 
                    f"(SELECT DISTINCT `{tbl_name}`.`code_stock` as code_share , MAX(`{tbl_name}`.`date_cal`) AS `latest_date` FROM `{tbl_name}` GROUP BY `{tbl_name}`.`code_stock` ORDER BY latest_date) as buffer group by latest_date order by latest_date desc"
                )
        # 执行 SQL
        with connection.cursor() as cursor:
            cursor.execute(sql)
            results = cursor.fetchall()  # 获取所有结果            
        # 处理结果（返回元组列表）
        for row in results:
            date_count, latest_date = row
            sh_his_list.append({"latest_date": latest_date,'stock_count':date_count})
        return sh_his_list
    rtn_list = [{'name':cal_tbl_cname_list[i],'tbl_name':cal_tbl_name_list[i],'list':get_daily_report_by_tbl(cal_tbl_name_list[i])} for i in range(len(cal_tbl_name_list))]
    return rtn_list

#  读取最新日期为某一日的 所有个股列表
def Get_stock_list_by_lasted_date(tbl_name,target_date)->list:
    def get_tbl_col(tbl_name):
        for buf_t in his_tbl_list:
            if buf_t._meta.db_table == tbl_name:
                return buf_t,'date_trans'
        for buf_t in cal_tbl_list:
            if buf_t._meta.db_table == tbl_name:
                return buf_t,'date_cal'
    target_tbl,date_col = get_tbl_col(tbl_name) 
    rtn_list =[]
    sql= f"select * from (SELECT DISTINCT code_stock,MAX({date_col}) as last_date  FROM {tbl_name}  GROUP BY code_stock) as buffer where buffer.last_date='{target_date}'"
    with connection.cursor() as cursor:
        cursor.execute(sql)
        results = cursor.fetchall()  # 获取所有结果      
    # 处理结果（返回元组列表）
    for row in results:
        code_stock, count = row
        buf_meta = StockMetaInfo.objects.get(code_stock= code_stock)
        rtn_list.append({"code_stock": code_stock,'stock_meta':buf_meta.to_stock_meta_dict()})
    return rtn_list
