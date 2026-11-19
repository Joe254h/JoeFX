"""Run the private local server. No broker login or order is performed on startup."""
import uvicorn


def main():
    uvicorn.run('joefx.app:create_app',factory=True,host='127.0.0.1',port=8765,
                log_level='info',access_log=False,server_header=False)


if __name__=='__main__':
    main()
