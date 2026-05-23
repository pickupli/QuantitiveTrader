import time
import requests
import random
def ak_retry_decorator(original_function):
    def wrapper(*args, **kwargs):
        retry_count = 0 
        while retry_count<5:
            try:             
                result = original_function(*args, **kwargs)
                return result
            except requests.exceptions.ConnectTimeout as to1:       
                time.sleep(random.random()*10)
            except requests.exceptions.ReadTimeout as to2:    
                time.sleep(random.random()*10)
            except requests.exceptions.ConnectionError as to3:       
                time.sleep(random.random()*10)
            retry_count = retry_count +1
        if retry_count>=5:
            raise Exception(f'尝试[{retry_count}]失败！' )
        return None
    return wrapper
