from threading import Thread
from time import time
import akshare as ak
from StockFilterApp.models import StockFilterRecordTbl,StockFiltedDetailTbl,StockSHHisTransactionDailyHfqTbl,StockSZHisTransactionDailyHfqTbl
import datetime
from StockFilterApp.filter_factory.Basic_Stock_Filter import StockFilterBasicDeamon
from django.db import IntegrityError
import pandas as pd

class StockVibrationRateFilterDeamon(StockFilterBasicDeamon):
    # 所有的日期变量 day 结束是字符串 date结束是datetime 类型
    def __init__(self,market_name,src_record,end_date,day_span,threshhold):        
        super().__init__()
        self.src_record_id = src_record
        self.FILTER_TYPE = self._VIVRATION_TYPE
        self.market_name =market_name
        self.day_span =day_span
        self.thresh_hold =threshhold
        self.indicator = False
        self.end_date = end_date
        recs = StockFilterRecordTbl.objects.filter(name_filter=self._VIVRATION_TYPE,src_record=self.src_record_id,date_1_filter=self.end_date,param_a=day_span,param_b = threshhold)
        self.start_date,self.end_date = self.get_last_trade_day_span(end_date, day_span)    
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
            start_str = self.start_date.strftime('%Y-%m-%d')
            end_str = self.end_date.strftime('%Y-%m-%d')
            if StockFiltedDetailTbl.objects.filter(code_rec=self.record_code,code_stock=code_stock).count()==0:
                retry_tag = True
                while retry_tag:
                    try:
                        his_table = StockSZHisTransactionDailyHfqTbl
                        if name_market=='上交所':
                            his_table = StockSHHisTransactionDailyHfqTbl
                        queryset = his_table.objects.filter(code_stock=code_stock,date_trans__gte=start_str,date_trans__lte=end_str).order_by('-date_trans')
                        data = list(queryset.values())
                        stock_zh_a_hist_df = pd.DataFrame.from_dict(data)
                        average_close_price = 0
                        # print(stock_zh_a_hist_df)
                        if stock_zh_a_hist_df.shape[0]>0:
                            average_close_price = stock_zh_a_hist_df.describe()['end_with']['mean']
                            max_top_price = stock_zh_a_hist_df.describe()['top_price']['max']
                            min_bottom_price = stock_zh_a_hist_df.describe()['bottom_price']['min']
                            # print('【%s】-【%s】最高价:[%d] 最低价:[%d]' % (code_stock,name_stock,max_top_price,min_bottom_price))
                            b_max = abs(max_top_price-average_close_price)*100/average_close_price
                            b_min = abs(min_bottom_price-average_close_price)*100/average_close_price
                            if b_max>threshhold or b_min>threshhold:
                                return (code_stock,"%s-%s日 最高价[%f] 最低价[%f] 均价[%f]" % (name_stock,end_str,b_max,b_min,average_close_price),-1,True)
                            '''
                            for buf_index in range(0,stock_zh_a_hist_df.shape[0]):
                                b_max = abs(stock_zh_a_hist_df['top_price'].values[buf_index]-average_close_price)*100/average_close_price
                                b_min = abs(stock_zh_a_hist_df['bottom_price'].values[buf_index]-average_close_price)*100/average_close_price
                                if b_max>threshhold or b_min>threshhold:
                                    return (code_stock,"%s-%s日 最高价[%f] 最低价[%f] 均价[%f]" % (name_stock,end_str,b_max,b_min,average_close_price),-1,True)                            
                            '''
                        else:
                            return (code_stock,"%s-%s日 无数据!" % (name_stock,end_str),-1,True)                
                        retry_tag = False
                    except Exception as e1:
                        import traceback
                        traceback.print_stack()
                        pass
                        
            else:
                return (code_stock,"ALREADY DONE" % (name_stock,end_str),-1,False)                
            return code_stock,name_stock,1,True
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
                print('%s [%s]' %(result[1],e.__str__()) )

            except Exception as e1:   
                print('%s [%s]' %(result[1],e1.__str__()) )
                import time,traceback,random
                traceback.print_exc()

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