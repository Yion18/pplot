
import os
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.pyplot import Figure
import matplotlib
matplotlib.use("qt5agg")

ourPath=os.path.dirname(os.path.abspath(__file__))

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
                raise IndexError('Wrong length for KWargs, pls keep same length or python goes boom boom')
            for i in range(0, desiredLength):
                itHasHappen=True
                (listOfKWArgsIfIsList[i]).append({key: value[i]})
        else:
            listOfKWArgs.append({key: value})
    return [[combineKWArgs(listOfKWArgs+([] if not(itHasHappen) else listOfKWArgsIfIsList[i]))] for i in range(desiredLength)]





def saveIMG(fig:Figure, name:str, path=ourPath)->None:
    fig.savefig(path+'/{}.jpg'.format(name))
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


def plotTemplate(x, y, /, labelx='x', labely='y', savePath=ourPath, saveName=None,*, xerr=None, yerr=None, legend=[], isLog:list[bool, bool]=[False, False], isHistogram=False, separatePointsThreshold=0, grids=[{'which':'major', 'axis':'both'}], limit=[[None, None],[None, None]], axisTicksRotation:list[float, float]=[0,0], fontSIZE=12, plotSize=[None, None], showPlot=True, **kwargs):


    x=list(filter(lambda e: e is not None, x))
    y=list(filter(lambda e: e is not None, y))
    legend=list(filter(lambda e: e is not None, legend))



    fig, ax=plt.subplots(figsize=(6.4 * (1 if plotSize[0] is None else plotSize[0]), 4.8 * (1 if plotSize[1] is None else plotSize[1])))
    line=[]
    isXListOfList=type(x[0]) is list or type(x[0]) is np.ndarray # Si x est un seul graphe ou plusieurs graphes -> si x[0] c'est float alors on a que un seul graphe, si c'est liste ou array, on en a plusieurs
    hasErrors=[not(xerr is None), not(yerr is None)]
    
    # Check si taille x = taille xerr
    for i, axxis in enumerate([{'x':[x, xerr]}, {'y':[y,yerr]}]):
        key, value = list(axxis.keys())[0], list(axxis.values())[0]
        if hasErrors[i] and len(value[0])!=len(value[1]): raise IndexError(f"plotTemplate : len({key}) must equal len({key}err) # add None if needed")
    
    
    
    ##
    # CODE BEING TESTED
    ##
    x_list = x if isXListOfList else [x]
    y_list = y if isXListOfList else [y]
    xerr_list = xerr if isXListOfList else [xerr]
    yerr_list = yerr if isXListOfList else [yerr]

    # Extract kwargs once
    kwargs_list = extractKWArgs(len(x_list), **kwargs) if isXListOfList else [kwargs]

    # WHICH PLOT TYPE
    # Use plot or errorbar
    plotFunction=ax.errorbar if any(hasErrors) else ax.plot # Pas utile FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF
    # Histogram
    if isHistogram: kwargs['drawstyle']='steps-mid'
    # If x_axis is strings -> we do histogram like
    if isinstance(x_list[0][0], str):
        if not all(lst == x_list[0] for lst in x_list):
            raise KeyError(f"plotTemplate : x lists must be the same if used with str")
        plt.xticks(ticks=range(len(x_list[0])), labels=x_list[0])

    for i in range(len(x_list)):
        # Process data
        xToPlot, yToPlot = doNeedToTakeOutPoints(x_list[i], y_list[i], separatePointsThreshold)
        
        # Get kwargs for this line
        kwargsTmp = kwargs_list[i][0] if isXListOfList else kwargs.copy()
        # print(kwargsTmp)
        # Add error bars if present
        for j, (key, err_list) in enumerate([('x', xerr_list), ('y', yerr_list)]):
            if hasErrors[j] and err_list[i] is not None:
                kwargsTmp[f'{key}err'] = err_list[i]
        
        line.append(plotFunction(xToPlot, yToPlot, **kwargsTmp)[0])
    
    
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
    if len(legend)!=0 :
        ax.legend(line, legend, fontsize=fontSIZE*0.75)

    ax.tick_params(axis='x', labelsize=fontSIZE)
    ax.tick_params(axis='y', labelsize=fontSIZE)

    for config in grids:
        ax.grid(**config)
    fig.tight_layout()

    if not(saveName is None):saveIMG(fig, saveName, savePath)
    if showPlot: plt.show()
    return fig, ax
