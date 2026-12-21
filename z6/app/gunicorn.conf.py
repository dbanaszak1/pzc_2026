import os

bind = '0.0.0.0:' + os.environ.get('PORT', '8080')
workers = 1  # Jeden proces roboczy, aby nie mieszać dwóch poziomów replikacji.
accesslog = '-'
errorlog = '-'
# Procesami zarządza platforma, więc wyłączamy interfejs gunicornc.
control_socket_disable = True
preload_app = False
