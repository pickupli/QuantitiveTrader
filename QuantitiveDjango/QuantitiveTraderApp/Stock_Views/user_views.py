from inspect import signature
from StockFilterApp.models import ShareUserMdl
from django.contrib import auth
from django.http import JsonResponse
from StockFilterApp.views_decorator.ajax_wrapper import portal_check
from StockFilterApp import views

from StockFilterApp import AppGlobals

import datetime

def user_register_ajax(request):
    @portal_check
    def biz_view(req, cur_user, ip,params):
        try:
            pUsername = params['username']
            pPassword = params['password']
            pValideCode = params['pValideCode']
            if pValideCode.lower() != request.session[AppGlobals._Register_CAPTCHA_SESSION_Name]:
                raise Exception("验证码出错");
            if len(pUsername) >10 :
                raise Exception("用户名不能超过10个字符");
            newUser = ShareUserMdl.objects.create_user(username=pUsername, email="", password=pPassword, is_active=0)
            # 记录用户的第一个IP
            new_ip = views.get_client_ip(request)
            newUser.record_ip_log(new_ip=new_ip)

        except Exception as e:
            ErrMsg = e.__str__()
            if e.__str__().__contains__("for key 'username'"):
                ErrMsg = '用户名已经被占用'
            rtnJson = {'AJAX_RESULT': False, 'ERR_MSG': ErrMsg}
        else:
            rtnJson = {'AJAX_RESULT': True, 'NEW_USER_NAME': pUsername, 'MSG': ''}

        return JsonResponse(rtnJson, safe=False)
    return biz_view(request)


def user_login_ajax(request):
    @portal_check
    def biz_view(req, cur_user, ip,params):
        try:
            pUsername = params['username']
            pPassword = params['password']
            newUsers = ShareUserMdl.objects.filter(username=pUsername);
            # 先判断用户名是否存在
            if len(newUsers) > 0:
                newUser = newUsers[0]
                if newUser.check_password(pPassword):
                    newUser = auth.authenticate(username=pUsername, password=pPassword)
                    if newUser is not None:
                        auth.login(request, newUser);
                        request.session[AppGlobals._LOGIN_SESSION_USER_Id] = newUser.id
                        request.session[AppGlobals._LOGIN_SESSION_USER_Name] = newUser.username
                        rtnJson = {'AJAX_RESULT': True, 'USER_ID': newUser.id, 'USER_INFO': newUser.to_base_user_dict(), 'MSG': ''}
                    else:
                        raise Exception("用户注册未批准或者用户资格被终止");
                else:
                    raise Exception("用户名密码不匹配");
            else:
                raise Exception("用户不存在");
        except Exception as e:
            # import traceback
            # traceback.print_exc()
            rtnJson = {'AJAX_RESULT': False, 'ERR_MSG': e.__str__()}
        return JsonResponse(rtnJson, safe=False)
    return biz_view(request)


def logout_ajax(request):
    @portal_check
    def biz_view(req, cur_user, ip,params):
        if not cur_user.is_anonymous:
            auth.logout(request)
        else:
            pass
        return JsonResponse({'AJAX_RESULT': True})
    return biz_view(request)


def get_user_info_ajax(request,user_id=0):
    @portal_check
    def biz_view(req, cur_user, ip, params):
        return JsonResponse({'AJAX_RESULT': True, 'USER_INFO': cur_user.to_base_user_dict()})
    return biz_view(request)


def user_pass_modify_ajax(request):
    @portal_check
    def biz_view(req, cur_user, ip,params):
        if cur_user.is_anonymous:
            raise Exception("未登录,不能修改用户信息")
        old_pass =params['old_pass']
        passwd=params['passwd']
        passwd_cfm=params['passwd_cfm']
        if not cur_user.check_password(old_pass):
            raise Exception('旧密码不匹配!')
        if len(passwd)<6:
            raise Exception('密码不能低于6位!')
        if passwd != passwd_cfm:
            raise Exception('确认密码不匹配!')
        cur_user.set_password(passwd)
        cur_user.save()
        rtnJson={'AJAX_RESULT':True}
        return JsonResponse(rtnJson, safe=False)
    return biz_view(request)


def get_cur_user_info_ajax(request):
    @portal_check
    def biz_view(req, cur_user, ip, params):
        rtn_json = {}
        target_user = cur_user
        # 先判断用户名是否存在
        if not target_user.is_anonymous:
            rtn_json = {'AJAX_RESULT': True, 'LOGIN_STATUS': True,'USER_IP': ip, 'USER_INFO': cur_user.to_base_user_dict()}
        else:
            rtn_json = {'AJAX_RESULT': True, 'LOGIN_STATUS': False,'USER_IP': ip, 'USER_INFO': ''}
        return JsonResponse(rtn_json)
    return biz_view(request)
