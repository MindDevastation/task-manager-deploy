# Copyright (c) 2019 - present AppSeed.us
import os

# Override with 127.0.0.1 only for local non-container smoke tests.
bind = "%s:%s" % (os.getenv("BIND_HOST", "0.0.0.0"), os.getenv("PORT", "5005"))
workers = int(os.getenv("WEB_CONCURRENCY", "1"))
accesslog = "-"
loglevel = "info"
capture_output = True
