"""Run the private local server. No broker login or order is performed on startup."""
import uvicorn


def main():
    # Uvicorn waits for open connections before lifespan shutdown runs, so an
    # open SSE stream would otherwise hold Ctrl+C/stop.ps1 until it times out.
    uvicorn.run('joefx.app:create_app',factory=True,host='127.0.0.1',port=8765,
                log_level='info',access_log=False,server_header=False,
                timeout_graceful_shutdown=2)


if __name__=='__main__':
    main()
