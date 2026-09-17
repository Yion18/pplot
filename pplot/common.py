import numpy as np
import pandas as pd
import os
import inspect
import sys
import cv2
import time
from typing import Optional, Type, List, TextIO, Union, Callable
from pandas.io.excel import ExcelFile
import getpass
import pathlib
import re
import playsound # type: ignore[misc]
import classModifier as cM
import threading

import xlsxwriter # type: ignore
from openpyxl.styles import PatternFill, Border, Alignment, Side
from openpyxl.cell import MergedCell
from openpyxl import load_workbook
from openpyxl.utils import range_boundaries




# =================== DIVERS

# loading bar
def loading_bar(current, total, bar_length=10):
    percent = current / total
    filled = int(bar_length * percent)
    bar = "#" * filled + "-" * (bar_length - filled)
    sys.stdout.write(f"\r|{bar}| {int(percent*100)}%")
    sys.stdout.flush()


def notif(sound='apple', sleep=0):
    def playsoundPersonal(sound):
        soundPath=ourPathCommon+r"\DownloadSounds"
        match sound:
            case 'apple':
                playsound.playsound(soundPath+r"\ApplePay.mp3")
            case 'sus':
                playsound.playsound(soundPath+r"\susSoundEffect.mp3")
            case 'error':
                playsound.playsound(soundPath+r"\Windows_xp_Error.mp3")
                
    sound_thread = threading.Thread(target=playsoundPersonal, args=((sound,)))
    # Start the thread. This runs the playsound function without blocking the main code.
    sound_thread.start()
    time.sleep(sleep)
    # sounds : apple, sus, error


def printDebug(toPrint:str):
    frame = inspect.currentframe()
    if frame is not None and printDebug_b:
        caller = frame.f_back
        if caller is not None:
            info = inspect.getframeinfo(caller)
            print(f'Info : [{os.path.basename(info.filename)}] {info.function} : ', toPrint)
    return





# =================== OPTIONS
pd.set_option('display.max_colwidth', 10)





# =================== WORKING DATA
directoryToCall=r"\1_CheckData"
fileToCall=r"\main.py"






# =================== METADATA
current_frame = inspect.currentframe()
if current_frame is not None:
   ourPathCommon = os.path.dirname(os.path.abspath(inspect.getfile(current_frame))) # This is path object
else:
   raise RuntimeError("CurrentFrame introuvable chépakoi, demander à mypy")

printDebug_b=True

# =================== FILE TO START
workingDirectory=ourPathCommon+directoryToCall
workingFile=workingDirectory+fileToCall


def startMe(fileToStartPathName=None):
    # Recup stack pour savoir quelle fichier appelle startMe
    callerFile=inspect.stack()[1]
    # Check si ce fichier est le main ou appelé par un autre fichier
    if callerFile.frame.f_globals.get("__name__")=="__main__":
        if fileToStartPathName is None:
            # souvent C:.../helper.py
            callerFrame_str = os.path.dirname(callerFile.filename)
            # on change en C:.../main.py
            fileToStartPathName=callerFrame_str+r'\main.py'

        exec(open(fileToStartPathName).read(), globals())

# =================== GLOBAL VARIABLES
excelExtension=['.xlsx', '.xls', '.xlsm', '.xlsb']
floatComparisonThreshold=1e-15



# =================== ERRORS
def errorTypes(errorToCheck: BaseException, errorTypesTbl: Optional[Type[BaseException]|List[Type[BaseException]]] = None,errorMessages: Optional[List[str]|str] = None,functionName: str = '', doAskContinue:tuple[bool, str]=(False, 'continue')) -> None:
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
    print("Program has been stopped due to an error.")
    sys.exit()


# =================== FILES STRINGS
def addFileExt(filePathAndName:str, ext:str)->str:
    if not(re.search(rf'\.{ext}$', filePathAndName)):
            filePathAndName=filePathAndName+'.'+ext
    return filePathAndName

# =================== STRING

def giveMeFilePathAndNameAndExt(filePathNameExt:str) -> tuple[str, str, str]:
    p = pathlib.Path(filePathNameExt)
    return str(p.parent), p.stem, p.suffix

# =================== LISTS
def addToList(list, element, position):
    return list[:position]+[element]+list[position:]


# =================== READ FILES


def readFile(PathFileAndExt:str, iWantDF=False,**kwargs)-> TextIO | ExcelFile | pd.DataFrame:
    # Pas toucher au fichier protégés
    try:
        _, ext_str=PathFileAndExt.rsplit('.',1)
        openedFile: Union[TextIO, ExcelFile, pd.DataFrame]
        match ext_str:
            case "txt"|"rpt":
                openedFile = open(PathFileAndExt)
            case "xlsx" | "xls" | "xlsm" | "xlsb":
                openedFile = pd.ExcelFile(PathFileAndExt)
                if iWantDF:
                    openedFile = pdStoopidExcelToDF(openedFile, **kwargs)
            case "csv":
                openedFile = pdReacCSV(PathFileAndExt, **kwargs)
            case _:
                raise cM.UnreadFileError(PathFileAndExt)
        return openedFile
    except Exception as e:
        errorTypes(e,[ValueError, FileNotFoundError, cM.UnreadFileError, PermissionError],[f"Wrong file name: {PathFileAndExt}:{e}", "File not Found: "+str(PathFileAndExt), str(e), str(e)], "readFile", doAskContinue=(True, 'retry'))
        return readFile(PathFileAndExt, iWantDF, **kwargs)




def pdStoopidExcelToDF(excelFile:pd.ExcelFile, noSourceSheet=False):
    df = pd.DataFrame()
    if isinstance(excelFile, pd.ExcelFile):
        for sheet_name in excelFile.sheet_names:
            oneSheet = pd.read_excel(excelFile, sheet_name, header=0)
            if not noSourceSheet:
                oneSheet['source_sheet'] = sheet_name  # Use the sheet_name variable
            df = pd.concat([df, oneSheet], ignore_index=True)
    return df


# number of files:
def filesInfos(folder_path, extension:list=[]):
    nbOfFiles = 0
    namesOfFiles = []
    
    # Convert extensions to lowercase for case-insensitive comparison
    extension_lower = [ext.lower() for ext in extension]
    
    for _, _, files in os.walk(folder_path):
        for file in files:
            # Get the file extension
            _, file_ext = os.path.splitext(file)
            
            # Check if the extension is in our list
            if extension and file_ext.lower() in extension_lower:
                namesOfFiles.append(str(file))
            elif extension:
                continue
            nbOfFiles += 1
    return nbOfFiles, namesOfFiles



def pdReacCSV(pathFile, columnsToDrop=['Unnamed: 0'], inplace=True, **kwargs):
    df=pd.read_csv(pathFile, **kwargs)
    for unwantedColumn in columnsToDrop:
        if unwantedColumn in df.columns:
            df.drop(columns=unwantedColumn, inplace=inplace)
    return df



# ========================== WRITE TO FILES
def writeListInTxtFile(filePathAndName, listToWrite):
    with open(filePathAndName, "w") as f:
        for item in listToWrite:
            f.write(f"{item}\n")
    return


def writeDfInCSVFile(filePathAndName, df):
    if (df is None):# or df.empty:
        # printDebug(f'Info : [common] writeDfInCSVFile : could not write df in {filePathAndName}')
        printDebug(f'programm did not write Nonetype df in {filePathAndName}')
        return
    filePathAndName=addFileExt(filePathAndName, 'csv')
    try:
        df.to_csv(filePathAndName)
    except Exception as e:
        errorTypes(e, [PermissionError], f'Permission Denied : {filePathAndName}', 'cmn.writeDfInCSVFile', doAskContinue=[True, 'retry'])
        return writeDfInCSVFile(filePathAndName, df)






# USE:
# condFormatingColumn={'columnToFormat' : (valueReference (if next is True put here true to have checkboxes, otherwise it is just true false), True for (TRUE/FALSE) // False for greater or less than, (color1, color2)), ...}
def writeDfInExcel(filePathAndName, df, sheet_name='Sheet1', functionToApplyOnExcelFormating:Optional[Callable]=None, kwargsForSpeFuntion:dict={}, condFormatingColumn:dict={}, nbOfLinesPerColor=1, mergeCellsFromColumn=[]):
    try:
        filePathAndName=addFileExt(filePathAndName, 'xlsx')
        with pd.ExcelWriter(filePathAndName, engine='xlsxwriter') as writer:
            df.to_excel(writer, index=False, sheet_name=sheet_name)
            
            workbook = writer.book
            if not isinstance(workbook, xlsxwriter.workbook.Workbook):
                raise ValueError('workbook is not Workbook type\nworkbook not Workbooking')
            workbook.set_properties({'author':str(getpass.getuser())})
            # workbook.properties.creator = str(getpass.getuser())
            worksheet = writer.sheets[sheet_name]
            

            # Apply our special function
            if functionToApplyOnExcelFormating is not None:
                worksheet=functionToApplyOnExcelFormating(worksheet, **kwargsForSpeFuntion)


            # === FORMATS ===
            # En-têtes
            header_format = workbook.add_format({
                'bold': True,
                'text_wrap': True,
                'valign': 'vcenter',
                'align': 'center',
                'fg_color': "#42A73D",
                'font_color': 'black',
                'border': 1,
                'font_size': 11
            })

            
            # === MISE EN FORME DES EN-TÊTES ===
            for col_num, column_name in enumerate(df.columns):
                worksheet.write(0, col_num, column_name, header_format)
            
            # === AJUSTEMENT AUTOMATIQUE DES LARGEURS DE COLONNES ===
            for col_num, column in enumerate(df.columns):
                # Largeur basée sur le nom de la colonne
                column_width = len(str(column)) + 2
                
                # Largeur basée sur le contenu (échantillonnage des 100 premières lignes)
                sample_size = min(100, len(df))
                if sample_size > 0:
                    max_content_width = df[column].head(sample_size).astype(str).str.len().max()
                    column_width = max(column_width, min(max_content_width + 2, 50))  # Max 50 caractères
                
                worksheet.set_column(col_num, col_num, column_width)

            
            # === INSERT CHECKBOX === TODO cassé car openpyxl les effaces, et réouvrir le fichier avec xlsxwriter supprimera les données :( => impossible d'avoir les cellules fusionnées ainsi que les checkbox ensemble pour le moment
            for column in condFormatingColumn:
                if condFormatingColumn[column][0] is True:
                    for row_num, value in enumerate(df[column], start=1):
                        worksheet.insert_checkbox(
                            row_num, df.columns.get_loc(column),                # row, col
                            value
                        )
                
            header = df.columns.tolist()
            nrows = len(df)


            # # === Cond. formating TRUE/FALSE
            for key, value in condFormatingColumn.items():
                if key not in header:
                    continue
                col_idx = header.index(key)  # zero-based
                if value[1] is True:

                   # Conditional format for TRUE
                    format_true = workbook.add_format({'bg_color': value[2][0]})
                    worksheet.conditional_format(
                        1, col_idx, nrows, col_idx,
                        {'type': 'cell',
                        'criteria': 'equal to',
                        'value': True,
                        'format': format_true}
                    )

                    # Conditional format for FALSE
                    format_false = workbook.add_format({'bg_color': value[2][1]})
                    worksheet.conditional_format(
                        1, col_idx, nrows, col_idx,
                        {'type': 'cell',
                        'criteria': 'equal to',
                        'value': False,
                        'format': format_false}
                    )

                else:
                    # --- Comparison > case ---
                    format_gt = workbook.add_format({'bg_color': value[2][0]})
                    worksheet.conditional_format(
                        1, col_idx, nrows, col_idx,
                        {'type': 'cell',
                        'criteria': 'greater than',
                        'value': value[0],
                        'format': format_gt}
                    )
                    # --- Comparison < case ---
                    format_lt = workbook.add_format({'bg_color': value[2][1]})
                    worksheet.conditional_format(
                        1, col_idx, nrows, col_idx,
                        {'type': 'cell',
                        'criteria': 'less than',
                        'value': value[0],
                        'format': format_lt}
                    )
            
            # === FONCTIONNALITÉS AVANCÉES ===
            
            # 1. Geler la première ligne
            worksheet.freeze_panes(1, 0)
            
            # 2. Ajouter des filtres automatiques
            if len(df) > 0:
                worksheet.autofilter(0, 0, len(df), len(df.columns) - 1)
            
            # 3. Masquer les lignes de grille (optionnel)
            worksheet.hide_gridlines(2)
            
            # 4. Définir la zone d'impression
            if len(df) > 0:
                worksheet.print_area(0, 0, len(df), len(df.columns) - 1)
            
            # 5. Centrer sur la page
            worksheet.center_horizontally()
            
            # 6. Marges
            worksheet.set_margins(0.5, 0.5, 0.75, 0.75)
        
        


        # === Merge cells using openpyxl ===
        # if mergeCellsFromColumn:
        wb = load_workbook(filePathAndName)
        worksheet = wb[sheet_name]
        name_cols = []
        for col_idx in range(1, worksheet.max_column + 1):
            cell = worksheet.cell(row=1, column=col_idx)
            if cell.value and str(cell.value) in mergeCellsFromColumn:
                name_cols.append(col_idx)
        for col in name_cols:
            start_row = 2  # skip header
            while start_row <= worksheet.max_row:
                value = worksheet.cell(row=start_row, column=col).value
                
                if value is None:
                    start_row += 1
                    continue
                    
                end_row = start_row
                while (end_row + 1 <= worksheet.max_row and 
                    worksheet.cell(row=end_row + 1, column=col).value == value):
                    end_row += 1
                    
                if end_row > start_row:
                    worksheet.merge_cells(start_row=start_row, start_column=col,
                                        end_row=end_row, end_column=col)
                start_row = end_row + 1
# wb.save(filePathAndName) #TODO remove

        def get_merged_cell_value_cell(worksheet, row, col):
            """Retourne la cellule principale d'une cellule fusionnée, ou la cellule elle-même"""
            cell = worksheet.cell(row=row, column=col)
            
            if isinstance(cell, MergedCell):
                # Trouver la plage de cellules fusionnées qui contient cette cellule
                for merged_range in worksheet.merged_cells.ranges:
                    if (merged_range.min_row <= row <= merged_range.max_row and 
                        merged_range.min_col <= col <= merged_range.max_col):
                        # Retourner la cellule en haut à gauche de la plage fusionnée
                        return worksheet.cell(row=merged_range.min_row, column=merged_range.min_col)
            return cell

        # === FORMATS CELLULES ===
        # Lignes alternées avec couleurs vertes
        row_even_format = {
            'fill': PatternFill(start_color='E4F6E4', end_color='E4F6E4', fill_type='solid'),
            'border': Border(
                left=Side(border_style='thin', color='E4F6E4'),
                right=Side(border_style='thin', color='E4F6E4'),
                top=Side(border_style='thin', color='E4F6E4'),
                bottom=Side(border_style='thin', color='E4F6E4')
            ),
            'alignment': Alignment(horizontal='center', vertical='center')
        }

        row_odd_format = {
            'fill': PatternFill(start_color='BDEFB4', end_color='BDEFB4', fill_type='solid'),
            'border': Border(
                left=Side(border_style='thin', color='BDEFB4'),
                right=Side(border_style='thin', color='BDEFB4'),
                top=Side(border_style='thin', color='BDEFB4'),
                bottom=Side(border_style='thin', color='BDEFB4')
            ),
            'alignment': Alignment(horizontal='center', vertical='center')
        }

        def apply_format_to_cell(cell, format_dict):
            """Applique un format openpyxl à une cellule"""
            if not isinstance(cell, MergedCell):
                if 'font' in format_dict:
                    cell.font = format_dict['font']
                if 'fill' in format_dict:
                    cell.fill = format_dict['fill']
                if 'border' in format_dict:
                    cell.border = format_dict['border']
                if 'alignment' in format_dict:
                    cell.alignment = format_dict['alignment']
            return

            # <class 'openpyxl.worksheet.cell_range.MultiCellRange'>

        # if worksheet.merged_cells:
        merged_ranges = worksheet.merged_cells.ranges
        def get_merged_block(cell):
            """Return the merged block (min_row, max_row, min_col, max_col) if cell is in one, else None"""
            for merged_range in merged_ranges:
                if cell.coordinate in merged_range:
                    return range_boundaries(str(merged_range))
            return None

        # === FORMATAGE DES DONNÉES vert alterné ===
        for col_idx, column_name in enumerate(df.columns):
            numLigne=0
            row_idx = 0
            while row_idx < len(df):
                cell = get_merged_cell_value_cell(worksheet, row_idx + 2, col_idx + 1)

                # Determine format (odd/even)
                colorGroup = (numLigne % 2) == 0
                fmt = row_even_format if colorGroup else row_odd_format

                # If cell is in a merged block → format the whole block at once
                merged_block = get_merged_block(cell)
                if merged_block:
                    min_col, min_row, max_col, max_row = merged_block
                    for r in range(min_row, max_row + 1):
                        for c in range(min_col, max_col + 1):
                            apply_format_to_cell(worksheet.cell(r, c), fmt)
                    row_idx += (max_row - min_row + 1)  # jump over merged block
                else:
                    apply_format_to_cell(cell, fmt)
                    row_idx += 1

                numLigne += 1
            wb.save(filePathAndName)


    except Exception as e:
        errorTypes(e, [PermissionError], f'Permission Denied : {filePathAndName}', 'writeDfInExcel', doAskContinue=(True, 'retry'))
        return writeDfInExcel(filePathAndName, df, sheet_name, functionToApplyOnExcelFormating, kwargsForSpeFuntion, condFormatingColumn, nbOfLinesPerColor)



def startFunctionIfFileDoesntExist(filePathName, function1:Callable, function2:Optional[Callable]=None, kwargsFunction2:dict={}, enforce=False, *args, **kwargs):
    if not os.path.exists(filePathName) or enforce:
        return function1(*args, **kwargs)
    else:
        _, nameFile, extFile=giveMeFilePathAndNameAndExt(filePathName)
        # print(f'Info : [common] startFunctionIfFileDoesntExist : {function1.__name__} not started for file "{nameFile+extFile}".')
        printDebug(f'{function1.__name__} not started for file "{nameFile+extFile}".')
        return None if function2 is None else function2(**kwargsFunction2)


# =================== MATHS

def isClose(vA, vB, refValue, axis='x'):
    if np.nan in vA + vB:
        return False
    match axis:
        case 'x':
            return np.abs(vA[0]-vB[0])<=refValue
        case 'y':
            return np.abs(vA[1]-vB[1])<=refValue
        case _:
            return False


def areVectorsClose(vA, vB, refValue)->bool:
    return np.linalg.norm(np.array(vA)-np.array(vB))<=refValue


def checkColumnSzMatrix(matrix):
    first_row_size = len(matrix[0])
    for row in matrix:
        if len(row) != first_row_size:
            return False
    return True


# =================== IMAGES

def showImage(imagePath: str, windowName: str = "Image"):
    img = cv2.imread(imagePath)
    if img is None:
        print(f"Failed to load image at: {imagePath}")
        return
    cv2.imshow(windowName, img)
    cv2.waitKey(0)
    cv2.destroyAllWindows()



# # show data structure
def describeDataStructure(data):
        bracket_map = {
                'list': ('[', ']'),
                'tuple': ('(', ')'),
                'set': ('{', '}'),
                'ndarray': ('<', '>'),
                'DataFrame' : ('/', '\\')
            }

        if isinstance(data, (type, np.dtype)):
            return str(data)

        # Base case: not a container
        if not isinstance(data, (list, tuple, set, np.ndarray, pd.DataFrame)):
            return type(data).__name__

        container_type = type(data).__name__
        open_bracket, close_bracket = bracket_map.get(container_type, ('[', ']'))

        types = []
        if isinstance(data, pd.DataFrame):
           print(data.dtypes) #TODO
           data=data.dtypes.tolist()
        print(data)
        for item in data:
            print('->', item)
            types.append(describeDataStructure(item))

        # Remove duplicates while preserving order
        seen = set()
        unique_types = []
        for t in types:
            if t not in seen:
                unique_types.append(t)
                seen.add(t)

        inner = ", ".join(unique_types)
        return f"{container_type}{open_bracket}{inner}{close_bracket}"
