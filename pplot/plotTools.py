
import os
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.pyplot import Figure
import matplotlib
import inspect
import re
import pandas

try:
    matplotlib.use("qtagg")
except ImportError:
    matplotlib.use("Agg")  # Repli automatique si Qt n'est pas disponible

ourPath=os.path.dirname(os.path.abspath(__file__))
from . import QOLManager

def combineKWArgs(listOfKWArgs:list[dict]):
    combined_kwargs = {k: v for d in listOfKWArgs for k, v in d.items()}    
    return combined_kwargs

def extractKWArgs(desiredLength=0,/, **kwargs): # transforme kwargs of list into list of kwargs
    listOfKWArgs=[]
    listOfKWArgsIfIsList=[]

    itHasHappen=False

    listOfKWArgsIfIsList=[[] for _ in range(desiredLength)]
    for key, value in kwargs.items():
        if isinstance(value, list):
            if desiredLength<len(value):
                value=value[:desiredLength]
            elif desiredLength>len(value):
                raise IndexError(f'Wrong length for KWargs, pls keep same length or python goes boom boom: {{{key}: {value}}}')
            for i in range(0, desiredLength):
                itHasHappen=True
                (listOfKWArgsIfIsList[i]).append({key: value[i]})
        else:
            listOfKWArgs.append({key: value})
    return [[combineKWArgs(listOfKWArgs+([] if not(itHasHappen) else listOfKWArgsIfIsList[i]))] for i in range(desiredLength)]





def saveIMG(fig:Figure, name:str, formatt:str="jpg", path=ourPath)->None:
    fig.savefig(str(path)+'/{}.{}'.format(name, formatt))
    return


def takeOutTooFarPoints(x, y, threshold=1000): # don't connect points too far

    # Compute distances between consecutive points
    distances = np.sqrt(np.diff(x)**2 + np.diff(y)**2)

    # Mask points where the distance to the previous point is too large
    mask = np.insert(distances > threshold, 0, False)  # Insert False for the first point

    # Apply the mask to x and y
    x_masked = np.ma.masked_where(mask, x)
    y_masked = np.ma.masked_where(mask, y)
    return x_masked, y_masked

def doNeedToTakeOutPoints(x, y, separatePointsThreshold):
    x=np.array(x).flatten()
    y=np.array(y).flatten()
    if separatePointsThreshold!=0:
        xToPlot, yToPlot=takeOutTooFarPoints(x, y, separatePointsThreshold)
    else:
        xToPlot=x
        yToPlot=y
    return [xToPlot, yToPlot]


def mean_array(array:np.array, isLog=False):
    '''
    Takes array of size n
    Outputs array with middle of the bins of size n-1
    '''
    if isLog:
        return np.sqrt(array[:-1] * array[1:])
    else:
        return np.convolve(array, [0.5, 0.5], mode='valid')


def plotTemplate(x, y, /, labelx='x', labely='y', savePath=ourPath, saveName=None,*, xerr=None, yerr=None, legend=[], isLog:list[bool, bool]=[False, False], isHistogram=False, separatePointsThreshold=0, fillBetweenThreshold=100, fillBetweenAlpha=0.2, grids=[{'which':'major', 'axis':'both'}], limit=[[None, None],[None, None]], axisTicksRotation:list[float, float]=[0,0], fontSIZE=12, plotSize=[None, None], showPlot=True, binWidth=1, axvlines:list[dict] | None=None, axfillbetween:list[dict] | None=None, annotations:list[dict] | None=None, **kwargs):

    # annotate, usage:
    # annotations=[{
    #     "text": f"x2 = {x2:.6e} s",
    #     "xy": (x2, half_max),
    #     "xytext": (20, 30),
    #     "textcoords": "offset points",
    #     "arrowprops": {"arrowstyle": "->", "color": "black"},
    # }]

    # axfillbetween=[{
    #     "x": x_array,
    #     "y1": array, # of max
    #     "y2": 0 ou array, # of min
    #     "alphy": 0.5,
    # }]

    x=list(filter(lambda e: e is not None, x))
    y=list(filter(lambda e: e is not None, y))
    legend=list(filter(lambda e: e is not None, legend))



    fig, ax=plt.subplots(figsize=(6.4 * (1 if plotSize[0] is None else plotSize[0]), 4.8 * (1 if plotSize[1] is None else plotSize[1])))
    line=[]
    isXListOfList = isinstance(x[0], (list, np.ndarray, pandas.Series, tuple)) # Si x est un seul graphe ou plusieurs graphes -> si x[0] c'est float alors on a que un seul graphe, si c'est liste ou array, on en a plusieurs
    hasErrors=[not(xerr is None), not(yerr is None)]
    
    # Check si taille x = taille xerr
    for i, axxis in enumerate([{'x':[x, xerr]}, {'y':[y,yerr]}]):
        key, value = list(axxis.keys())[0], list(axxis.values())[0]
        if hasErrors[i] and len(value[0])!=len(value[1]): raise IndexError(f"plotTemplate : len({key}) must equal len({key}err) # add None if needed")
    
    
    
    ##
    # CODE BEING TESTED: cas avec un seul element
    ##
    x_list = x if isXListOfList else [x]
    y_list = y if isXListOfList else [y]
    xerr_list = xerr if isXListOfList else [xerr]
    yerr_list = yerr if isXListOfList else [yerr]

    # Extract kwargs once
    kwargs_list = extractKWArgs(len(x_list), **kwargs) if isXListOfList else [kwargs]
    # print(kwargs_list)

    isHistogramPerPlot = isinstance(isHistogram, (list, tuple, np.ndarray))
    if isHistogramPerPlot and len(isHistogram) != len(x_list):
        raise ValueError("plotTemplate : isHistogram must contain one boolean per plot")

    def perPlotValues(value, name):
        if isinstance(value, (list, tuple, np.ndarray)):
            if len(value) != len(x_list):
                raise ValueError(f"plotTemplate : {name} must contain one value per plot")
            return list(value)
        return [value] * len(x_list)

    fillBetweenThresholds = perPlotValues(fillBetweenThreshold, 'fillBetweenThreshold')
    fillBetweenAlphas = perPlotValues(fillBetweenAlpha, 'fillBetweenAlpha')

    # If x_axis is strings -> use the same categories for every plot.
    if isinstance(x_list[0][0], str):
        if not all(lst == x_list[0] for lst in x_list):
            raise KeyError("plotTemplate : x lists must be the same if used with str")
        plt.xticks(ticks=range(len(x_list[0])), labels=x_list[0])

    for i in range(len(x_list)):
        # Get kwargs for this line
        kwargsTmp = kwargs_list[i][0] if isXListOfList else kwargs.copy()

        hasExtraEdge = len(x_list[i]) == len(y_list[i]) + 1
        histogramRequested = isHistogram[i] if isHistogramPerPlot else isHistogram
        useHistogram = hasExtraEdge if not isHistogramPerPlot and not histogramRequested else bool(histogramRequested)

        if hasExtraEdge:
            x_edges = np.asarray(x_list[i])
            widths = np.diff(x_edges)
            # x_centers = x_edges[:-1] + widths / 2
            x_centers = mean_array(x_edges, isLog=isLog[0]) # On prend le milieu de chaque bin
            if useHistogram:
                plotFunction = ax.bar
                xToPlot, yToPlot = doNeedToTakeOutPoints(x_centers, y_list[i], separatePointsThreshold)
                kwargsTmp["width"] = widths - np.min(widths) * (1 - binWidth)
            else:
                plotFunction = ax.errorbar if any(hasErrors) else ax.plot
                xToPlot, yToPlot = doNeedToTakeOutPoints(x_centers, y_list[i], separatePointsThreshold)
        elif useHistogram:
            plotFunction = ax.hist
            xToPlot, yToPlot = x_list[i], y_list[i]
        else:
            plotFunction = ax.errorbar if any(hasErrors) else ax.plot
            xToPlot, yToPlot = doNeedToTakeOutPoints(x_list[i], y_list[i], separatePointsThreshold)

        # Si errorbar a trop de points, on fait un fill between
        useFillBetween = (
            not useHistogram
            and fillBetweenThresholds[i] is not None
            and len(yToPlot) >= fillBetweenThresholds[i]
            and yerr_list is not None
            and yerr_list[i] is not None
            and (xerr_list is None or xerr_list[i] is None)
        )
        if useFillBetween:
            plotFunction = ax.fill_between

        # Add error bars if present
        for j, (key, err_list) in enumerate([('x', xerr_list), ('y', yerr_list)]):
            if hasErrors[j] and err_list[i] is not None:
                kwargsTmp[f'{key}err'] = err_list[i]

        if useFillBetween:
            y_error = np.asarray(yerr_list[i])
            if y_error.ndim == 2 and y_error.shape[0] == 2:
                y_lower = yToPlot - y_error[0]
                y_upper = yToPlot + y_error[1]
            else:
                y_lower = yToPlot - y_error
                y_upper = yToPlot + y_error
            line_kwargs = kwargsTmp.copy()
            line_kwargs.pop('yerr', None)
            line_kwargs.pop('xerr', None)
            fill_kwargs = {'alpha': fillBetweenAlphas[i]}
            error_color = line_kwargs.pop('ecolor', None)
            line_format = line_kwargs.pop('fmt', None)
            for key in ('elinewidth', 'capsize', 'capthick', 'errorevery', 'barsabove', 'lolims', 'uplims', 'xlolims', 'xuplims'):
                line_kwargs.pop(key, None)
            color = line_kwargs.get('color', line_kwargs.get('c', error_color))
            if color is not None:
                fill_kwargs['color'] = color
            ax.fill_between(xToPlot, y_lower, y_upper, **fill_kwargs)
            plot_args = (xToPlot, yToPlot) if line_format is None else (xToPlot, yToPlot, line_format)
            out = ax.plot(*plot_args, **line_kwargs)
            line.append(out[0])
        elif useHistogram and not hasExtraEdge:
            out = plotFunction(yToPlot, bins=xToPlot, **kwargsTmp)
            line.append(out[2][0])
        else:
            out = plotFunction(xToPlot, yToPlot, **kwargsTmp)
            if isinstance(out, list):
                line.append(out[0])
            else:
                line.append(out)
    
    # Add vertical lines
    if axvlines is not None:
        for lineConfig in axvlines:
            ax.axvline(**lineConfig)

    # TODO: améliorer fillbetween pour qu'on lui donne juste xmin et x max et que automatiquement il fill dedans
    if axfillbetween is not None:
        for fillConfig in axfillbetween:
            ax.fill_between(**fillConfig)

    if annotations is not None:
        for annotationConfig in annotations:
            ax.annotate(**annotationConfig)


    
    # for i in range(len(x) if isXListOfList else 1):
    #     if isXListOfList: # None si on veut graphe avec ou sans analytique
    #         xToPlot, yToPlot=doNeedToTakeOutPoints(x[i], y[i], separatePointsThreshold)

    #         # Selecting only kwargs of interest
    #         kwargsTmp=extractKWArgs(len(x), **kwargs)[i][0]

    #         # Add errors to kwargs
    #         for j, axxis in enumerate([{'x':xerr}, {'y':yerr}]):
    #             key, value = list(axxis.keys())[0], list(axxis.values())[0]
    #             if hasErrors.bools[j] and not(value[i] is None): kwargsTmp[f'{key}err']=value

    #         line.append(plotFunction(xToPlot, yToPlot, **kwargsTmp)[0]) # extractKWArgs sépare les kwargs spécifiques et génériques
    #     elif not(isXListOfList):
    #         xToPlot, yToPlot=doNeedToTakeOutPoints(x, y, separatePointsThreshold)

    #         # Add errors to kwargs
    #         for j, axxis in enumerate([{'x':xerr}, {'y':yerr}]):
    #             key, value = list(axxis.keys())[0], list(axxis.values())[0]
    #             if hasErrors.bools[j] and not(value is None): kwargs[f'{key}err']=value

    #         line.append(plotFunction(xToPlot, yToPlot, **kwargs)[0])

    ##
    # END
    ##


    if isLog[0]:ax.set_xscale('log')
    if isLog[1]:ax.set_yscale('log')

    ax.set_xlabel(labelx, fontsize=fontSIZE)
    ax.set_ylabel(labely, fontsize=fontSIZE)
    # ax.set_xticklabels(ax.get_xticklabels(), rotation=axisTicksRotation[0])
    # ax.set_yticklabels(ax.get_yticklabels(), rotation=axisTicksRotation[1])
    ax.tick_params(axis="x", rotation=axisTicksRotation[0])
    ax.tick_params(axis="y", rotation=axisTicksRotation[1])
    ax.set_xlim([limit[0][0], limit[0][1]])
    ax.set_ylim([limit[1][0], limit[1][1]])

    # print(line)
    # print(legend)
    if len(legend)!=0 :
        ax.legend(line, legend, fontsize=fontSIZE*0.75)

    ax.tick_params(axis='x', labelsize=fontSIZE)
    ax.tick_params(axis='y', labelsize=fontSIZE)

    for config in grids:
        ax.grid(**config)
    fig.tight_layout()

    if not(saveName is None):
        matchh = re.search(r"(.+)\.(jpg|eps|svg|png)", saveName)
        if matchh:
            saveNamee=matchh.group(1)
            formatt=matchh.group(2)
        else:
            saveNamee=saveName
            formatt="jpg"
        saveIMG(fig, saveNamee, formatt, savePath)
    if showPlot: plt.show()
    return fig, ax
    

def writeDfInFile(filePathAndNameAndExt, df, append=False):
    filePathAndNameAndExt=addFileExt(filePathAndNameAndExt, 'csv') # standard in csv
    if (df is None):# or df.empty:
        # printDebug(f'Info : [common] writeDfInCSVFile : could not write df in {filePathAndName}')
        printDebug(f'programm did not write Nonetype df in {filePathAndNameAndExt}')
        return
    try:
        df.to_csv(filePathAndNameAndExt, mode='a' if append else 'w', header=not append)
    except Exception as e:
        QOLManager.errorTypes(e, [PermissionError], f'Permission Denied : {filePathAndNameAndExt}', '[plotTemplate.py]writeDfInCSVFile', doAskContinue=[True, 'retry'])
        return writeDfInFile(filePathAndNameAndExt, df, append=append)

def addFileExt(filePathAndName:str, ext:str)->str:
    if not(re.search(rf'\.{ext}$', filePathAndName)):
            filePathAndName=filePathAndName+'.'+ext
    return filePathAndName


def printDebug(toPrint:str):
    frame = inspect.currentframe()
    if frame is not None:
        caller = frame.f_back
        if caller is not None:
            info = inspect.getframeinfo(caller)
            print(f'Info : [{os.path.basename(info.filename)}] {info.function} : ', toPrint)
    return
