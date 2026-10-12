import sys
import os
# from playsound3 import playsound
import threading
import time
import inspect
from typing import Optional, Type, List

ourPath = os.path.dirname(os.path.abspath(__file__))
#  soundPath=ourPath+r"/DownloadSounds"


# loading bar
def loading_bar(current, total, bar_length=10):
    percent = current / total
    filled = int(bar_length * percent)
    bar = "#" * filled + "-" * (bar_length - filled)
    sys.stdout.write(f"\r|{bar}| {int(percent*100)}%")
    sys.stdout.flush()


# def notif(sound='apple', sleep=0):
#     def playsoundPersonal(sound):
#         match sound:
#             case 'apple':
#                 playsound(os.path.join(soundPath, "ApplePay.mp3"))
#             case 'sus':
#                 playsound(os.path.join(soundPath, "susSoundEffect.mp3"))
#             case 'error':
#                 playsound(os.path.join(soundPath, "Windows_xp_Error.mp3"))
# 
#     try: 
#         sound_thread = threading.Thread(target=playsoundPersonal, args=((sound,)))
#         # Start the thread. This runs the playsound function without blocking the main code.
#         sound_thread.start()
#     except Exception as e:
#         errorTypes(e, BaseException,'Unable to use notif {e}')
#     time.sleep(sleep)
#     # sounds : apple, sus, error


def printDebug(toPrint:str):
    frame = inspect.currentframe()
    if frame is not None:
        caller = frame.f_back
        if caller is not None:
            info = inspect.getframeinfo(caller)
            print(f'Info : [{os.path.basename(info.filename)}] {info.function} : ', toPrint)
    return


# =================== ERRORS
def errorTypes(errorToCheck: BaseException, errorTypesTbl: Optional[Type[BaseException]|List[Type[BaseException]]] = None,errorMessages: Optional[List[str]|str] = None,functionName: str = '', doAskContinue:tuple[bool, str]=(False, 'continue'), ignore=False) -> None:
    notif('error', sleep=1.5)
    if errorTypesTbl is None:
        errorTypesTbl = []
    if errorMessages is None:
        errorMessages = []

    if not isinstance(errorMessages, list):
        errorMessages=[errorMessages]
    if not isinstance(errorTypesTbl, list):
        errorTypesTbl=[errorTypesTbl]
    errorTypesTbl.append(BaseException)
    errorMessages.append("Unknown Error: "+str(type(errorToCheck))+" "+ str(errorToCheck))

    for idx, errorType in enumerate(errorTypesTbl):
        if errorType is not None and isinstance(errorToCheck, errorType):
            callerFile = (os.path.abspath(inspect.stack()[1].filename)).split('Python\\')[-1]
            print(f"Error [{callerFile}] {functionName}\n" + errorMessages[idx])
            break
    if doAskContinue[0]:
        input('Program paused, press any key to '+('continue' if doAskContinue[1]=='' else doAskContinue[1]))
        return
    if ignore:
        return
    print("Program has been stopped due to an error.")
    sys.exit()
