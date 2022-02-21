from flask import Flask
import json
from ctypes import *
from flask import Response, request, abort, jsonify
from werkzeug.exceptions import HTTPException
import time
from datetime import datetime

# Server settings
server_host  = "0.0.0.0"
server_port  = 8080
server_debug = False

# Global variables for logs
application_version = "1.0"

app = Flask(__name__)

# Error Loging function
def log(message = "",errType=None, endpoint = None):
    # Log file name
    f = open("logs/log_"+str(datetime.today().strftime("%Y_%m_%d"))+".txt", "a")
    f.write("#Application version: {}\n".format(application_version))
    f.write("#Timestamp: {}\n".format(datetime.today().strftime("%Y-%m-%d %H:%M:%S") ))
    if errType != None:
        f.write("#Type: {}\n".format(str(errType)))
    if endpoint != None:
        f.write("#Endpoint: {}\n".format(str(endpoint)))
    f.write("{}".format(str(message)))
    f.write("\n\n")
    f.close()

# Init catlib
try:
    catlib = CDLL("lib/libccat.so")
except Exception as e:
    catlib = None
    log(e, "Lib invoke exception", None)

# Exception handle
@app.errorhandler(HTTPException)
def handle_exception(e):
    """Return JSON instead of HTML for HTTP errors."""
    # start with the correct headers and status code from the error
    response = e.get_response()
    response.data = json.dumps({
        "code": e.code,
        "name": e.name,
        "description": e.description,
    })

    log(json.loads(response.data), "Server error handle", request.path)
    response.content_type = "application/json"
    # White error to log
    return response

# Validation before running request
@app.before_request 
def validateJson(): 
    try:
        if request.get_json() == None:
            # Actually we dont care if json is empty... Its just here for exception :)
            print("Empty JSON")
    except:
        return Response(json.dumps({"status": "error", "message": "Bad JSON"}), mimetype='application/json')

# Init endpoint
@app.route("/api/init", methods=['POST'])
def init():
    req = request.get_json()
    if req is not None and 'serialport' in req and 'vmserial' in req and 'vmversion' in req:

        _port = req['serialport'].encode('utf-8')
        _vmserial = req['vmserial'].encode('utf-8')
        _vmversion = req['vmversion'].encode('utf-8')
        
        # PMT Solution lib invoke
        try:
            catlib.ccat_init.restype = c_char_p
            catlib.ccat_init.argtypes = [c_char_p, c_char_p, c_char_p]
            res = json.loads(catlib.ccat_init(_port, _vmserial, _vmversion).decode())
            # Log error results
            if res['Result'] != "OK":
                log("req:" + str(req) + "\n" + "res:" + str(res), "Lib error result", request.path)
        except Exception as e:
            log(e, "Exception", request.path)
            res = {"status": "error", "message": "error connecting to reader, run self correction routine", "exception": str(e)}
    else:
        res = {"status": "error", "message": "missing data"}    

    return Response(json.dumps(res), mimetype='application/json')

# Set comm parameters
@app.route("/api/setcomm", methods=['POST'])
def comm():
    req = request.get_json()
    if req is not None and 'authip' in req and 'authport' in req and 'tmsip' in req and 'tmsport' in req:

        _authip = req['authip'].encode('utf-8')
        _authport = req['authport']
        _tmsip = req['tmsip'].encode('utf-8')
        _tmsport = req['tmsport']
        
        # PMT Solution lib invoke
        try:
            catlib.ccat_setcomm.restype = c_char_p
            catlib.ccat_setcomm.argtypes = [c_char_p, c_int, c_char_p, c_int]
            res = json.loads(catlib.ccat_setcomm(_authip, _authport, _tmsip, _tmsport).decode())
            # Log error results
            if res['Result'] != "OK":
                log("req:" + str(req) + "\n" + "res:" + str(res), "Lib error result", request.path)
        except Exception as e:
            log(e, "Exception", request.path)
            res = {"status": "error", "message": "error connecting to reader, run self correction routine", "exception": str(e)}
    else:
        res = {"status": "error", "message": "missing data"}    

    return Response(json.dumps(res), mimetype='application/json')

# Download parameters
@app.route("/api/downloadparams", methods=['POST', "GET"])
def params():
    # PMT Solution lib invoke
    try:
        catlib.ccat_downloadparameters.restype = c_char_p
        res = json.loads(catlib.ccat_downloadparameters().decode())
        # Log error results
        if res['Result'] != "OK":
            log(str(res), "Lib error result", request.path)
    except Exception as e:
        log(e, "Exception", request.path)
        res = {"status": "error", "message": "error connecting to reader, run self correction routine", "exception": str(e)}

    return Response(json.dumps(res), mimetype='application/json')

# Reset (Make this as custom function)
@app.route("/api/reset", methods=['POST', "GET"])
def reset():
    # PMT Solution lib invoke
    try:
        catlib.ccat_warmreset.restype = c_char_p
        res = json.loads(catlib.ccat_warmreset().decode())
        # Log error results
        if res['Result'] != "OK":
            log(str(res), "Lib error result", request.path)
    except Exception as e:
        log(e, "Exception", request.path)
        res = {"status": "error", "message": "error connecting to reader, run self correction routine", "exception": str(e)}
    return Response(json.dumps(res), mimetype='application/json')

# Transaction
@app.route("/api/transaction", methods=['POST'])
def transaction():
    req = request.get_json()
    if req is not None and 'amount' in req and 'currency' in req:

        _amount = req['amount'].encode('utf-8')
        _currency = req['currency'].encode('utf-8')

        # PMT Solution lib invoke
        try:
            catlib.ccat_transaction.restype = c_char_p
            catlib.ccat_transaction.argtypes = [c_char_p, c_char_p]
            res = json.loads(catlib.ccat_transaction(_amount, _currency).decode())
            # Log error results
            if res['Result'] != "OK":
                log("req:" + str(req) + "\n" + "res:" + str(res), "Lib error result", request.path)
        except Exception as e:
            log(e, "Exception", request.path)
            res = {"status": "error", "message": "error connecting to reader, run self correction routine", "exception": str(e)}
    else:
        res = {"status": "error", "message": "missing data"}    

    return Response(json.dumps(res), mimetype='application/json')

# Capture
@app.route("/api/capture", methods=['POST'])
def capture():
    req = request.get_json()
    if req is not None and 'amount' in req:
        
        _amount = message['amount'].encode('utf-8')

        # PMT Solution lib invoke
        try:
            catlib.ccat_capture.restype = c_char_p
            catlib.ccat_capture.argtypes = [c_char_p]
            res = json.loads(catlib.ccat_capture(_amount).decode())
            # Log error results
            if res['Result'] != "OK":
                log("req:" + str(req) + "\n" + "res:" + str(res), "Lib error result", request.path)
        except Exception as e:
            log(e, "Exception", request.path)
            res = {"status": "error", "message": "error connecting to reader, run self correction routine", "exception": str(e)}
    else:
        res = {"status": "error", "message": "missing data"}    

    return Response(json.dumps(res), mimetype='application/json')

# Reversal
@app.route("/api/reversal", methods=['POST'])
def reversal():
    # PMT Solution lib invoke
    try:
        catlib.ccat_reversal.restype = c_char_p
        res = json.loads(catlib.ccat_reversal().decode())
        # Log error results
        if res['Result'] != "OK":
            log(str(res), "Lib error result", request.path)
    except Exception as e:
        log(e, "Exception", request.path)
        res = {"status": "error", "message": "error connecting to reader, run self correction routine", "exception": str(e)}

    return Response(json.dumps(res), mimetype='application/json')

# Cancel
@app.route("/api/cancel", methods=['POST'])
def cancel():
    # PMT Solution lib invoke
    try:
        catlib.ccat_canceltransaction.restype = c_char_p
        res = json.loads(catlib.ccat_canceltransaction().decode())
        # Log error results
        if res['Result'] != "OK":
            log(str(res), "Lib error result", request.path)
    except Exception as e:
        log(e, "Exception", request.path)
        res = {"status": "error", "message": "error connecting to reader, run self correction routine", "exception": str(e)}

    return Response(json.dumps(res), mimetype='application/json')

# Who are you
@app.route("/api/whoareyou", methods=['POST'])
def whoareyou():
    # PMT Solution lib invoke
    try:
        catlib.ccat_whoareyou.restype = c_char_p
        res = json.loads(catlib.ccat_whoareyou().decode())
        # Log error results
        if res['Result'] != "OK":
            log(str(res), "Lib error result", request.path)
    except Exception as e:
        log(e, "Exception", request.path)
        res = {"status": "error", "message": "error connecting to reader, run self correction routine", "exception": str(e)}

    return Response(json.dumps(res), mimetype='application/json')

# Payment options
@app.route("/api/paymentoptions", methods=['POST'])
def paymentoptions():
    req = request.get_json()
    if req is not None and 'openloop' in req and 'closedloop' in req:
        _openloop = int(req['openloop'].encode('utf-8'), 0)
        _closesloop = int(req['closedloop'].encode('utf-8'), 0)

        # PMT Solution lib invoke
        try:
            catlib.ccat_setpaymentoptions.restype = c_char_p
            catlib.ccat_setpaymentoptions.argtypes = [c_byte, c_byte]
            res = json.loads(catlib.ccat_setpaymentoptions(_openloop, _closesloop).decode())
            # Log error results
            if res['Result'] != "OK":
                log("req:" + str(req) + "\n" + "res:" + str(res), "Lib error result", request.path)
        except Exception as e:
            log(e, "Exception", request.path)
            res = {"status": "error", "message": "error connecting to reader, run self correction routine", "exception": str(e)}
    else:
        res = {"status": "error", "message": "missing data"}

    return Response(json.dumps(res), mimetype='application/json')


if __name__ == "__main__":
    try:
        app.run(host=server_host, port=server_port ,debug=server_debug)
    except Exception as e:
        log("Server settings: " + str(server_host) + ":" + str(server_port) + "\nDebug: " + str(server_debug) + "\n" + str(e), "Startup", None)