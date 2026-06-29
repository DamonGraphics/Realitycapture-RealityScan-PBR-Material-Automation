import PIL 
import numpy 
import os
import webview
import configparser


config = configparser.ConfigParser()
config.read('config.ini')




webview.create_window('Material Automation', './Frontend/index.html')
webview.start(debug=True, gui='edgehtml', http_server=True)