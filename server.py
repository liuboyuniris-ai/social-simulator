import http.server
import socketserver
import os

# Define the port you want to use
PORT = 8000

# Set the directory you want to serve. 
# Changing directory to the folder containing this script and index.html
web_dir = os.path.dirname(os.path.abspath(__file__))
os.chdir(web_dir)

# Create the request handler
Handler = http.server.SimpleHTTPRequestHandler

# Start the server
with socketserver.TCPServer(("", PORT), Handler) as httpd:
    print(f"Serving Social Simulator at http://localhost:{PORT}")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down the server...")
        httpd.server_close()
