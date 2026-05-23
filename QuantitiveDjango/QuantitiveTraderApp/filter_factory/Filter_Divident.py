from threading import Thread
from time import time
import akshare as ak
from StockFilterApp.models import StockFilterRecordTbl,StockFiltedDetailTbl,StockDividendHisTbl
import datetime
from StockFilterApp.filter_factory.Basic_Stock_Filter import StockFilterBasicDeamon
from django.db import IntegrityError
import pandas as pd
from django.db.models import Sum


class DividentRateFilterDeamon(StockFilterBasicDeamon):
    # 所有的日期变量 day 结束是字符串 date结束是datetime 类型
    def __init__(self,market_name,src_record_id,target_date,day_span,divident_rate):        
        super().__init__()
        self.FILTER_TYPE = self._VIVRATION_TYPE
        self.market_name =market_name
        self.divident_rate =divident_rate
        self.thresh_hold = divident_rate
        self.src_record_id = src_record_id
        self.indicator = False
        self.end_date = target_date
        recs = StockFilterRecordTbl.objects.filter(name_filter=self._DIVIDEND_TYPE,src_record=src_record_id,date_1_filter=self.end_date,param_b=divident_rate)
        self.start_date,self.end_date = target_date ,target_date 
        if len(recs)==0:
            raise Exception('无记录.不能生成任务')
        else:
            pool_rec = recs[0]
            self.record_code = pool_rec.id_record        
            if pool_rec.job_indicator == 0: # 说明上次有任务执行到一半 服务器停机
                wr_pool = self.get_filter_worker_pool()
                if wr_pool==None:
                    self.set_filter_worker_pool(self.task_pool)
                else:
                    self.task_pool = wr_pool
            else:
                raise Exception('数据已经计算完毕 请从结果中查找!')

    # 计算KDJ 指数
    def calculate_rate(self,params):
        try:
            code_stock,name_stock,name_market,target_day,day_span,threshhold = params
            start_str = self.start_date.strftime('%Y%m%d')
            target_year = self.end_date.year
            if StockFiltedDetailTbl.objects.filter(code_rec=self.record_code,code_stock=code_stock).count()==0:
                retry_tag = True
                retry_count = 0
                while retry_tag:
                    try:
                        if retry_count>5:
                            return (code_stock,name_stock,-1,True)             
                        retry_count = retry_count +1
                        divident_rate_peryear = StockDividendHisTbl.objects.filter(report_period__year = target_year,code_stock=code_stock).aggregate(total=Sum('bonus_cash_dividend_rate'))['total']/100
                        retry_tag = False
                        if divident_rate_peryear>=threshhold*100:
                            return (code_stock,name_stock,divident_rate_peryear,True)   
                        else:
                            return (code_stock,name_stock,-1,True)   
                    except TypeError as e0:
                        return (code_stock,'[%s]无分红记录' % name_stock,-1,True)   
                    except Exception as e1:
                        import time
                        time.sleep(5)                        
            else:
                return (code_stock,"ALREADY DONE" % (name_stock,target_year),-1,False)                
        except Exception as e:
            return code_stock,e.__str__(),-1,False
    def worker_done(self,result):
        try:          
            code_stock,name_stock,result_a, record_switch=result
            try:
                if record_switch:
                        # print('准备插入记录:[%s] [%s] [%d] ' %(code_stock,name_stock,result_a) )
                        sql_result = StockFiltedDetailTbl.objects.create(
                            code_rec = self.record_code,
                            code_stock = result[0],
                            name_stock = result[1],
                            result_a = int(result[2]),
                            result_b = 0,
                            result_c = 0,
                            result_d = 0,
                            is_qualified = 1 if result_a > 0 else 0 ,
                            rec_time = datetime.datetime.now()
                        )
                        # print('+++++++%s' % result[1])
            except IntegrityError as e:   
                pass
            except Exception as e1:   
                pass

        except Exception as e1:
            import time,traceback,random
            traceback.print_exc()
    def job_done(self):
        self.clear_filter_worker_pool()
        rec = StockFilterRecordTbl.objects.get(id_record = self.record_code)
        rec.job_indicator = 1
        rec.accomplish_time = datetime.datetime.now()
        rec.save()
        self.clear_filter_worker_pool()
        self.clear_filter_deamon()

    def record_qualified_detail(self):
        pass