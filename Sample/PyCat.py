#!/usr/bin/python
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import cgi
from socketserver import ThreadingMixIn
import threading
from ctypes import *

catlib = CDLL("./libccat.so")

class Server(BaseHTTPRequestHandler):
    def _set_headers(self):
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        
    def do_HEAD(self):
        self._set_headers()
        
    # GET sends back a Hello world message
    def do_GET(self):
        self._set_headers()
        self.wfile.write(json.dumps({'hello': 'world', 'received': 'ok'}))
        
    # POST echoes the message adding a JSON field
    def do_POST(self):
        ctype = cgi.parse_header(self.headers['Content-Type'])
        
        # refuse to receive non-json content
        if ctype[0] != 'application/json':
            self.send_response(400)
            self.end_headers()
            return
            
        length = int(self.headers['content-length'])
        message = json.loads(self.rfile.read(length).decode())
        if (self.path.startswith('/api/init')):
            # init library
            _port = message['serialport'].encode('utf-8')
            _vmserial = message['vmserial'].encode('utf-8')
            _vmversion = message['vmversion'].encode('utf-8')
            catlib.ccat_init.restype = c_char_p
            catlib.ccat_init.argtypes = [c_char_p, c_char_p, c_char_p]
            _res = json.loads(catlib.ccat_init(_port, _vmserial, _vmversion).decode())
            if _res['Result'] != "OK":
                return self.sendResponse(json.dumps(_res), 404, 'application/json')
            return self.sendResponse(json.dumps(_res), 200, 'application/json')

        if (self.path.startswith('/api/setcomm')):
            # set comm params library
            _autip = message['authip'].encode('utf-8')
            _authport = message['authport']
            _tmsip = message['tmsip'].encode('utf-8')
            _tmsport = message['tmsport']
            catlib.ccat_setcomm.restype = c_char_p
            catlib.ccat_setcomm.argtypes = [c_char_p, c_int, c_char_p, c_int]
            _res = json.loads(catlib.ccat_setcomm(_autip, _authport, _tmsip, _tmsport).decode())
            if _res['Result'] != "OK":
                return self.sendResponse(json.dumps(_res), 404, 'application/json')
            return self.sendResponse(json.dumps(_res), 200, 'application/json')

        if (self.path.startswith('/api/downloadparams')):
            # do9wnload paramaters
            catlib.ccat_downloadparameters.restype = c_char_p
            _res = json.loads(catlib.ccat_downloadparameters().decode())
            if _res['Result'] != "OK":
                return self.sendResponse(json.dumps(_res), 404, 'application/json')
            return self.sendResponse(json.dumps(_res), 200, 'application/json')

        #warm reset
        if (self.path.startswith('/api/reset')):
            # do9wnload paramaters
            catlib.ccat_warmreset.restype = c_char_p
            _res = json.loads(catlib.ccat_warmreset().decode())
            if _res['Result'] != "OK":
                return self.sendResponse(json.dumps(_res), 404, 'application/json')
            return self.sendResponse(json.dumps(_res), 200, 'application/json')

        # Transaction
        if (self.path.startswith('/api/transaction')):
            _amount = message['amount'].encode('utf-8')
            _currency = message['currency'].encode('utf-8')
            catlib.ccat_transaction.restype = c_char_p
            catlib.ccat_transaction.argtypes = [c_char_p, c_char_p]
            _res = json.loads(catlib.ccat_transaction(_amount, _currency).decode())
            if _res['Result'] != "OK":
                return self.sendResponse(json.dumps(_res), 404, 'application/json')
            return self.sendResponse(json.dumps(_res), 200, 'application/json')

        # Capture
        if (self.path.startswith('/api/capture')):
            _amount = message['amount'].encode('utf-8')
            catlib.ccat_capture.restype = c_char_p
            catlib.ccat_capture.argtypes = [c_char_p]
            _res = json.loads(catlib.ccat_capture(_amount).decode())
            if _res['Result'] != "OK":
                return self.sendResponse(json.dumps(_res), 404, 'application/json')
            return self.sendResponse(json.dumps(_res), 200, 'application/json')

        # Reversal
        if (self.path.startswith('/api/reversal')):
            # do9wnload paramaters
            catlib.ccat_reversal.restype = c_char_p
            _res = json.loads(catlib.ccat_reversal().decode())
            if _res['Result'] != "OK":
                return self.sendResponse(json.dumps(_res), 404, 'application/json')
            return self.sendResponse(json.dumps(_res), 200, 'application/json')

        if (self.path.startswith('/api/cancel')):
            # do9wnload paramaters
            catlib.ccat_canceltransaction.restype = c_char_p
            _res = json.loads(catlib.ccat_canceltransaction().decode())
            if _res['Result'] != "OK":
                return self.sendResponse(json.dumps(_res), 404, 'application/json')
            return self.sendResponse(json.dumps(_res), 200, 'application/json')

        if (self.path.startswith('/api/whoareyou')):
            # do9wnload paramaters
            catlib.ccat_whoareyou.restype = c_char_p
            _res = json.loads(catlib.ccat_whoareyou().decode())
            if _res['Result'] != "OK":
                return self.sendResponse(json.dumps(_res), 404, 'application/json')
            return self.sendResponse(json.dumps(_res), 200, 'application/json')

        if (self.path.startswith('/api/paymentoptions')):
            # set comm params library
            _openloop = int(message['openloop'].encode('utf-8'), 0)
            _closesloop = int(message['closedloop'].encode('utf-8'), 0)
            catlib.ccat_setpaymentoptions.restype = c_char_p
            catlib.ccat_setpaymentoptions.argtypes = [c_byte, c_byte]
            _res = json.loads(catlib.ccat_setpaymentoptions(_openloop, _closesloop).decode())
            if _res['Result'] != "OK":
                return self.sendResponse(json.dumps(_res), 404, 'application/json')
            return self.sendResponse(json.dumps(_res), 200, 'application/json')
        else:
            return self.sendResponse('Not found.', 404, 'text/plain')        # read the message and convert it into a python dictionary

    def sendResponse(self, res, status, type):
        self.send_response(status)
        self.send_header('Content-type', type)
        self.end_headers()
        # Send the html message
        self.wfile.write(res.encode('utf-8'))
        return

class ThreadedHTTPServer(ThreadingMixIn, HTTPServer):
    """Handle requests in a separate thread."""

def run(server_class=HTTPServer, handler_class=Server, port=8080):
    server_address = ('', port)
    #httpd = server_class(server_address, handler_class)
    httpd = ThreadedHTTPServer(server_address, handler_class)
    
    print ('Starting httpd on port %d...' % port)
    httpd.serve_forever()

def test():
    # init library
    _port = "/dev/ttyACM0".encode('utf-8')
    _vmserial = "012345678912".encode('utf-8')
    _vmversion = "00.00.01".encode('utf-8')
    catlib.ccat_init.restype = c_char_p
    catlib.ccat_init.argtypes = [c_char_p, c_char_p, c_char_p]
    _res = json.loads(catlib.ccat_init(_port, _vmserial, _vmversion))

    if _res['Result'] != "OK":
        print("Cannot init CAT Library")
        return

    # set comm params library
    # production
    _autip = "80.66.102.38".encode('utf-8')
    # test server
    # _autip = "80.66.101.213".encode('utf-8')
    _authport = 4110
    # production 
    _tmsip = "80.66.102.38".encode('utf-8')
    _tmsport = 4110
    catlib.ccat_setcomm.restype = c_char_p
    catlib.ccat_setcomm.argtypes = [c_char_p, c_int, c_char_p, c_int]
    _res = json.loads(catlib.ccat_setcomm(_autip, _authport, _tmsip, _tmsport))

    if _res['Result'] != "OK":
        print("Cannot set communication parameters")
        return

    _amount = "000000000010".encode('utf-8')
    _currency = "978".encode('utf-8')
    catlib.ccat_transaction.restype = c_char_p
    catlib.ccat_transaction.argtypes = [c_char_p, c_char_p]
    _res = json.loads(catlib.ccat_transaction(_amount, _currency))

    if _res['Result'] != "OK":
        print("Transaction Failed: " + _res['Code'])
        return

    _amount = "000000000005".encode('utf-8')
    _currency = "978".encode('utf-8')
    catlib.ccat_transaction.restype = c_char_p
    catlib.ccat_transaction.argtypes = [c_char_p]
    _res = json.loads(catlib.ccat_capture(_amount))

    if _res['Result'] != "OK":
        print("Capture Failed: " + _res['Code'])
        return

if __name__ == "__main__":
    from sys import argv
    

    if len(argv) == 2:
        run(port=int(argv[1]))
    else:
        run()

    #test()
