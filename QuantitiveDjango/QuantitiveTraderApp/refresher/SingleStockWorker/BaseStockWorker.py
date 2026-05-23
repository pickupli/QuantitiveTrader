
#一个单独股票的处理流程
from abc import abstractmethod
from dataclasses import dataclass
from datetime import datetime


class BaseStockWorker():
    def __init__(self,code_stock,name_stock,name_market,queue_name):
        self.code_stock=code_stock
        self.name_stock=name_stock
        self.name_market=name_market
        self.queue_name=queue_name
        self.start_moment=datetime.now()

    @abstractmethod
    def process_refresh(self):
        pass

    def rec_moment(self):
        last_moment = self.start_moment
        self.start_moment = datetime.now()
        t_span = self.start_moment - last_moment
        t_lag_str =f"{int(t_span.seconds/60)}:{int(t_span.seconds%60)}.{int(t_span.microseconds / 10000)}"
        return t_lag_str
