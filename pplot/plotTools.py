
import os
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.pyplot import Figure
from matplotlib.ticker import FuncFormatter, StrMethodFormatter
import matplotlib
import inspect
import re
import pandas
from pathlib import Path
import sys

import os
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.pyplot import Figure
from matplotlib.ticker import FuncFormatter, StrMethodFormatter
from matplotlib.transforms import blended_transform_factory
import matplotlib
import inspect
import re
import pandas
from pathlib import Path
import sys

try:
    matplotlib.use("qtagg")
except ImportError:
    matplotlib.use("Agg")  # Repli automatique si Qt n'est pas disponible

LIST_TYPES = (list, np.ndarray, pandas.Series, tuple)

mainPathName = Path(sys.modules["__main__"].__file__).resolve()
callerPath = mainPathName.parent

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
        if isinstance(value, LIST_TYPES):
            if desiredLength<len(value):
                value=value[:desiredLength]
            elif desiredLength>len(value):
                raise IndexError(f'Wrong length for KWargs, pls keep same length or python goes boom boom: {{{key}: {value}}}')
            for i in range(0, desiredLength):
                itHasHappen=True
                if value[i] is not None:
                    (listOfKWArgsIfIsList[i]).append({key: value[i]})
        else:
            listOfKWArgs.append({key: value})
    return [[combineKWArgs(listOfKWArgs+([] if not(itHasHappen) else listOfKWArgsIfIsList[i]))] for i in range(desiredLength)]





def saveIMG(fig:Figure, name:str, formatt:str="jpg", path=ourPath, dpi=None)->None:
    kwargs = {}
    if dpi is not None:
        kwargs["dpi"] = dpi
    fig.savefig(Path(path) / f"{name}.{formatt}", **kwargs)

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



def plotTemplate(x, y,
                /,
                labelx='x', labely='y',
                savePath=callerPath, saveName=None,
                *,
                xerr=None, yerr=None,
                legend=[],
                isLog:list[bool, bool]=[False, False, False],
                isHistogram=(False, False),
                isContour = False,
                separatePointsThreshold=0, fillBetweenThreshold=100, fillBetweenAlpha=0.2, binWidth=1, grids=[{'which':'major', 'axis':'both'}], limit=[[None, None],[None, None]], axisTicksRotation:list[float, float]=[0,0],
                fontSize=12,
                plotRange=(0,1),
                plotSize=[None, None], showPlot=True, closeFig=True,
                axvlines:list[dict] | None=None, axhlines:list[dict] | None=None,
                axfillbetween:list[dict] | None=None, annotations:list[dict] | None=None,
                title = None,
                # forceMultiplePlotsForUnlikelySituation = False, # si on a plusieurs x et y qui font la même taille, éviter de faire plot2D au lieux de plusieurs plot normaux
                **kwargs):

    # Use fill_between:
    # Automatically selects errorbar, simply put the fillBetweenThreshold low


    # isHistogram:
    # 1: Utiliser histogram ou plot normal
    # 2: Utiliser bar (True, vrai histograme) ou stairs (False,)

    # if x==2Dmap and (y==None or y==list)
    # then we do a 2D graph
    # legend[0] = legende de la barre sur le côté
    # si legend[i] est None: pas de barre, si legend[i] est "" on dessine bar sans nom

    # annotate, usage:
    # annotations=[{
    #     "text": f"x2 = {x2:.6e} s",
    #     "xy": (x2, half_max),
    #     "xytext": (20, 30),
    #     "textcoords": "offset points",
    #     "ha": "right",
    #     "arrowprops": {"arrowstyle": "->", "color": "black"},
    #     "color":"red",
    #     "fontsize": 16
    # }]

    # axfillbetween=[{
    #     "x": x_array,
    #     "y1": array, # of max
    #     "y2": 0 ou array, # of min
    #     "alpha": 0.5,
    # }]

    # axvlines_config = [
    #     {
    #         "x": ...,
    #         "ymin": 0,
    #         "ymax": 1,
    #         "color": "red",
    #         "linestyle": "--"
    #     }]

    # axhlines_config = [
    #       {
    #           "y": ...,
    #           "xmin": 0,
    #           "xmax": 1,
    #           "color": "red",
    #           "linestyle": "--"
    #       }]

    # HIDDEN KWARGS:
    # cman_norm = (min:float, max:float)   # choisir les bornes de la norm
    # dpi       = int                      # dpi de la figure sauvegardée
    dpi  = kwargs.pop("dpi"      , None)

    # Distinguish a 2D grid (two coordinate axes plus a value matrix) from
    # multiple curves (one x/y vector pair per curve).
    y = list(y) if isinstance(y, LIST_TYPES) else y


    def to_grid_map(x, y=None):
        """Retourne (xs, ys, Z), ou None si ce n'est pas une grille.
        - xs, ys : coordonnées 2D, même shape que Z (ou (ny+1, nx+1) pour des bins), ou None
        - Z : map 2D (ny, nx) (si pas de coordonnées, y devient Z)"""
        try:
            if y is None:
                Z = np.asarray(x)
                return (None, None, Z) if Z.ndim == 2 else None

            Z = np.asarray(y)

            # Cas 1 : x = (xs, ys), deux listes 1D de longueurs nx et ny, y éventuellement aplati
            if len(x) == 2 and np.ndim(x[0]) == 1 and np.ndim(x[1]) == 1:
                # On suppose qu'on fait pas de graphe 2D avec seulement 2x2=4 pixels car wtf (on évite ce cas limite alors)
                if all(len(a) == 2 for a in (*x, *y)):
                    return None
                
                xs, ys = np.asarray(x[0]), np.asarray(x[1])
                nx, ny = len(xs), len(ys)
                if Z.size == nx * ny:                    # centres
                    Z = Z.reshape(ny, nx)
                elif Z.size == (nx - 1) * (ny - 1):      # bins (+1)
                    Z = Z.reshape(ny - 1, nx - 1)
                else:
                    return None
                xx, yy = np.meshgrid(xs, ys)             # indexing="xy" -> shape (ny, nx)
                return xx, yy, Z

            # Cas 2 : x = (xx, yy) du meshgrid, ou x = tableau 2D
            x = np.asarray(x)
            if x.ndim == 3 and x.shape[0] == 2:
                xx, yy = x[0], x[1]
                n, m = xx.shape
                if Z.ndim == 2 and Z.shape in {(n, m), (n-1, m-1), (n-1, m), (n, m-1)}:
                    return xx, yy, Z
            # elif x.ndim == 2 and Z.ndim == 2 and Z.shape in {x.shape, (x.shape[0]-1, x.shape[1]-1)}:
            else:
                return None                     # x 2D sans coordonnées exploitables
        except (ValueError, TypeError):
            pass
        return None

    def is_grid_map(x, y=None):
        return to_grid_map(x, y) is not None

    # test_1x = np.array([[1,2],[1,2]])
    # test_1y = np.array([[0,0],[1,1]])
    # print(is_grid_map(test_1x, test_1y))
    # test_2x = np.array([[1,2],[2,3]])
    # test_2y = None
    # print(is_grid_map(test_2x, test_2y))
    # test_3x = np.array([[1,2,3],[4,5,6],[1,2,3]])
    # test_3y = np.array([[1,2],[3,4]])
    # print(is_grid_map(test_3x, test_3y))
    # test_4x = np.array([[1,2],[4,5],[2,3]])
    # test_4y = np.array([[1,2],[3,4]])
    # print(is_grid_map(test_4x, test_4y))
    # test_5x = [[1,2],[1]]
    # test_5y = [[1,2],[3]]
    # print(is_grid_map(test_5x, test_5y))
    # test_6x = np.array([1,2])
    # test_6y = np.array([1,2])
    # print(is_grid_map(test_6x, test_6y))
    # test_7x = np.array([[1,2,3,4,5], [1,2,3,4,5]])
    # test_7y = np.array([1,2,3,4,5]*5)
    # print(is_grid_map(test_7x, test_7y))

    isSingleGridMap = is_grid_map(x, y)
    # Keep None entries in multi-series input so x/y/legend indices stay aligned.
    isYListOfList = (
        not isSingleGridMap
        and (y is not None)
        and any(isinstance(value, LIST_TYPES) for value in y if value is not None)
    )

    # Nettoyage:
    # Si plusieurs graphes: on retire ceux qui ont une entrée x None et le y correspondant
    # Pour le reste, on transforme les entrées en liste
    if is_grid_map(x, y):                 # un seul graphe 2D : pas touche
        pass
    elif isYListOfList:                   # Si list of list, on retire les graphes en None
        if y is None:
            x = [xi for xi in x if xi is not None]
        else:
            pairs = [(xi, yi) for xi, yi in zip(x, y) if xi is not None]
            x = [xi for xi, _ in pairs]
            y = [yi for _, yi in pairs]
    else:                                 # on transform x en liste (si c'est un pd.Series par exemple)
        x = list(x)
        if y is not None:
            y = list(y)


    legend = list(legend) if isinstance(legend, LIST_TYPES) else [legend]

    fig, ax=plt.subplots(figsize=(6.4 * (1 if plotSize[0] is None else plotSize[0]), 4.8 * (1 if plotSize[1] is None else plotSize[1])))
    line=[]

    # Check si c'est un ou plusieurs graphes
    '''
    on check y car dans le cas 2D on a x= (..., ...) et y=...
    '''
    hasErrors=[not(xerr is None), not(yerr is None)]
    
    # Check si taille x = taille xerr
    for i, axxis in enumerate([{'x':[x, xerr]}, {'y':[y,yerr]}]):
        key, value = list(axxis.keys())[0], list(axxis.values())[0]
        if hasErrors[i] and len(value[0])!=len(value[1]): raise IndexError(f"plotTemplate : len({key}) must equal len({key}err) # add None if needed")

    ##
    # CODE BEING TESTED: cas avec un seul element
    ##
    x_list = x if isYListOfList else [x]
    y_list = y if isYListOfList else [y]
    xerr_list = xerr if isYListOfList else [xerr]
    yerr_list = yerr if isYListOfList else [yerr]

    if isYListOfList and len(x_list) != len(y_list):
        raise ValueError("plotTemplate : x and y must contain one entry per plot")

    gridMaps = [is_grid_map(x_values, y_values) for x_values, y_values in zip(x_list, y_list)]

    if sum(gridMaps)>=2:
        # raise TypeError("[plotTemplate] : it looks like you are trying to plot multiple 2Dmaps on the same plot, cmon man, what are you doing ???")
        print("[plotTemplate] It looks like you are trying to plot multiple 2Dmaps on the same plot, please be carefull on those dangerous lands")

    # Si on a une gridMaps dans les x values, alors les kwargs sont spécifique à chaque "plot.line"
    if any(gridMaps) and len(gridMaps)!=1 and not all(isinstance(val, LIST_TYPES) for val in kwargs.values()):
        raise KeyError("plotTemplate : It looks like you are trying to plot a 2Dmap with other lines types, please care that the kwargs are all designed as list with None values for each plot that does not have it in its function definition.")

    # Extract kwargs once
    kwargs_list = extractKWArgs(len(y_list), **kwargs) if isYListOfList else [kwargs]

    # See if isHistogram is list of (bool, bool)
    isHistogramPerPlot = isinstance(isHistogram[0], LIST_TYPES)
    if isHistogramPerPlot and len(isHistogram) < len(x_list):
        raise ValueError("plotTemplate : isHistogram must contain one boolean per plot")
    # See if isContour is list of (bool, bool)
    isContourPerPlot = isinstance(isContour, LIST_TYPES)
    if isContourPerPlot and len(isContour) < len(x_list):
        raise ValueError("plotTemplate : isContour must contain one boolean per plot")

    # See if other lists are the same length as the number of plots
    def perPlotValues(value, name):
        if isinstance(value, LIST_TYPES):
            if len(value) < len(x_list):
                raise ValueError(f"plotTemplate : {name} must contain one value per plot")
            return list(value)
        return [value] * len(x_list)
    fillBetweenThresholds = perPlotValues(fillBetweenThreshold, 'fillBetweenThreshold')
    fillBetweenAlphas = perPlotValues(fillBetweenAlpha, 'fillBetweenAlpha')

    # If x_axis is strings -> use the same categories for every plot.
    first_x = next((values for values in x_list if values is not None), None)
    if first_x is not None and len(first_x) > 0 and isinstance(first_x[0], str):
        if not all(lst == first_x for lst in x_list):
            raise KeyError("plotTemplate : x lists must be the same if used with str")
        plt.xticks(ticks=range(len(first_x)), labels=first_x)

    # We plot per graph
    def is_it_square(matrix):
        if matrix is None or not isinstance(matrix, LIST_TYPES):
            return False
        return all(isinstance(row, LIST_TYPES) and len(row) == len(matrix)for row in matrix)

    plot_x_ranges = []
    for i, (x_values, y_values) in enumerate(zip(x_list, y_list)):
        if gridMaps[i] or y_values is None:
            continue
        if len(x_values) not in (len(y_values), len(y_values) + 1):
            continue
        raw_x = np.asarray(x_values)
        if raw_x.ndim != 1 or raw_x.dtype.kind not in "iuf":
            continue
        finite_x = raw_x[np.isfinite(raw_x)]
        if isLog[0]:
            finite_x = finite_x[finite_x > 0]
        if finite_x.size:
            x_min, x_max = finite_x.min(), finite_x.max()
            if isLog[0]:
                log_x_min, log_x_max = np.log(x_min), np.log(x_max)
                plot_x_ranges.append((log_x_max - log_x_min, log_x_min, log_x_max))
            else:
                plot_x_ranges.append((x_max - x_min, x_min, x_max))

    reference_x_range = max(plot_x_ranges, default=None, key=lambda x_range: x_range[0])

    # TODO implémenter l'utilisation d'histogrammes si on donne les edges
    
    line_plot_indices = []
    for i in range(len(y_list)):
        # Get kwargs for this line
        kwargsTmp = kwargs_list[i][0] if isYListOfList else kwargs.copy()

        is2Dmap = gridMaps[i] or (
            y_list[i] is None and is_it_square(x_list[i])
        )
        hasExtraEdge = (
            not is2Dmap
            and y_list[i] is not None
            and len(x_list[i]) == len(y_list[i]) + 1
        )
        hasIncompatibleLengths_exceptOne = (
            not is2Dmap
            and y_list[i] is not None
            and len(x_list[i]) != len(y_list[i])
            and not hasExtraEdge
        )

        histogramRequested     = bool(isHistogram[i][0]) if isHistogramPerPlot else isHistogram[0]
        trueHistogramRequested = bool(isHistogram[i][1]) if isHistogramPerPlot else isHistogram[1]
        useHistogram           = histogramRequested or bool(hasIncompatibleLengths_exceptOne)
        contourRequested       = bool(isContour[i]) if isContourPerPlot else isContour

        if is2Dmap:
            # xs, ys : coordonnées 2D (même shape que Z, ou +1 pour des bins) ou None
            xxs, yys, Z = to_grid_map(x_list[i], y_list[i])

            if xxs is None:                                   # pas de coordonnées
                plotFunction = ax.contour if contourRequested else ax.imshow
                xyToPlot, zToPlot = None, Z                   # valeurs seules
            else:
                if contourRequested:
                    plotFunction = ax.contour
                    if xxs.shape != Z.shape:                  # bins -> centres 2D (contour les exige)
                        xxs = 0.25 * (xxs[1:, 1:] + xxs[:-1, 1:] + xxs[1:, :-1] + xxs[:-1, :-1])
                        yys = 0.25 * (yys[1:, 1:] + yys[:-1, 1:] + yys[1:, :-1] + yys[:-1, :-1])
                else:
                    plotFunction = ax.pcolormesh
                xyToPlot, zToPlot = (xxs, yys), Z
        elif hasIncompatibleLengths_exceptOne:
            plotFunction = ax.hist
            yToPlot = x_list[i]
            xToPlot = y_list[i]
            kwargsTmp["rwidth"]=binWidth
        elif hasExtraEdge or useHistogram: # Si on veut histogram et len x == len y, ou automatiquement histogram si len x=len y+1
            x_edges = np.asarray(x_list[i])
            if hasExtraEdge:
                widths = np.diff(x_edges)
                x_centers = mean_array(x_edges, isLog=isLog[0]) # On prend le milieu de chaque bin
            else: # len x == len y
                x = np.asarray(x_edges, dtype=float)  # longueur N
                diff = np.diff(x)
                x_edgesOfBins = np.empty(len(x) + 1, dtype=float)
                x_edgesOfBins[1:-1] = 0.5 * (x[:-1] + x[1:])
                x_edgesOfBins[0] = x[0] - 0.5 * diff[0]
                x_edgesOfBins[-1] = x[-1] + 0.5 * diff[-1]
                x_centers=mean_array(x_edgesOfBins, isLog=isLog[0])
                widths = np.diff(x_edgesOfBins)

            if useHistogram:
                if trueHistogramRequested:
                    plotFunction = ax.bar
                    xToPlot, yToPlot = doNeedToTakeOutPoints(x_centers, y_list[i], separatePointsThreshold)
                    kwargsTmp["width"] = widths - np.min(widths) * (1 - binWidth)
                else:
                    plotFunction = ax.stairs
                    if hasExtraEdge:
                        yToPlot, xToPlot = x_list[i], y_list[i]
                    else:
                        yToPlot, xToPlot = x_edgesOfBins, y_list[i]
            else:
                # Si len_x=len_y+1 mais qu'on demande pas d'histograme:
                plotFunction = ax.errorbar if any(hasErrors) else ax.plot
                xToPlot, yToPlot = doNeedToTakeOutPoints(x_centers, y_list[i], separatePointsThreshold)
        else:
            plotFunction = ax.errorbar if any(hasErrors) else ax.plot
            xToPlot, yToPlot = doNeedToTakeOutPoints(x_list[i], y_list[i], separatePointsThreshold)

        plot_range_selection = slice(None)
        if not is2Dmap:
            raw_x_to_plot = np.asarray(xToPlot)
            if (reference_x_range is not None and len(xToPlot) == len(yToPlot) and raw_x_to_plot.ndim == 1 and raw_x_to_plot.dtype.kind in "iuf"):
                _, reference_x_min, reference_x_max = reference_x_range
                if isLog[0]:
                    range_start = np.exp(reference_x_min + plotRange[0] * (reference_x_max - reference_x_min))
                    range_stop = np.exp(reference_x_min + plotRange[1] * (reference_x_max - reference_x_min))
                else:
                    range_start = reference_x_min + plotRange[0] * (reference_x_max - reference_x_min)
                    range_stop = reference_x_min + plotRange[1] * (reference_x_max - reference_x_min)
                plot_range_selection = ((raw_x_to_plot >= range_start) & (raw_x_to_plot <= range_stop))
            else:
                start = round(plotRange[0] * len(xToPlot))
                stop = round(plotRange[1] * len(xToPlot))
                plot_range_selection = slice(start, stop)
            xToPlot = xToPlot[plot_range_selection]
            yToPlot = yToPlot[plot_range_selection]

        # Si errorbar a trop de points, on fait un fill between
        useFillBetween = (
            not useHistogram
            and not is2Dmap
            and fillBetweenThresholds[i] is not None
            and len(yToPlot) >= fillBetweenThresholds[i]
            and yerr_list is not None
            and yerr_list[i] is not None
            and (xerr_list is None or xerr_list[i] is None)
        )
        # TODO voir dessous comment c'est utilisé le fill_between
        if useFillBetween:
            plotFunction = ax.fill_between

        line_count = len(line)

        # Add error bars if present
        for j, (key, err_list) in enumerate([('x', xerr_list), ('y', yerr_list)]):
            if not is2Dmap and hasErrors[j] and err_list[i] is not None:
                kwargsTmp[f'{key}err'] = np.asarray(err_list[i])[..., plot_range_selection]

        # print(f"[Debug] {plotFunction.__name__}")
        if useFillBetween:
            y_error = np.asarray(yerr_list[i])[..., plot_range_selection]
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
        # elif useHistogram and not hasExtraEdge and not is2Dmap: # TODO
        # elif plotFunction.__name__=="hist": # TODO
        #     out = plotFunction(yToPlot, **kwargsTmp)
        #     line.append(out[2][0])
        elif is2Dmap:
            # axe z en log
            norm = kwargsTmp.pop("cman_norm", None)
            if norm is None and (len(isLog) == 3 and (isinstance(isLog[2], LIST_TYPES) and isLog[2][i]) or (not isinstance(isLog[2], LIST_TYPES) and isLog[2])):
                vmin = zToPlot.min() if not np.isclose(zToPlot.min(), 0.0) else zToPlot.max() * 1e-6
                norm = matplotlib.colors.LogNorm(vmin=vmin, vmax=zToPlot.max())
            elif norm is not None:
                if not isinstance(norm, LIST_TYPES) or any([element is None for element in norm]):
                    raise ValueError(f"Bro, cman_norm should be a list of two elements: {norm}")
                vmin = norm[0] if not np.isclose(zToPlot.min(), 0.0) else norm[1] * 1e-6
                norm = matplotlib.colors.LogNorm(vmin=vmin, vmax=norm[1])

            if xyToPlot is None:                      # pas de coordonnées : imshow(Z) / contour(Z)
                out = plotFunction(zToPlot, norm=norm, **kwargsTmp)
            else:
                out = plotFunction(*xyToPlot, zToPlot, norm=norm, **kwargsTmp)

            if i < len(legend) and legend[i] is not None: # Pas de cbar si legend[i] est None
                map_label = legend[i] if legend[i] else None # Si string pas vide
                # cbar = ax.figure.colorbar(out, ax=ax, label=map_label)
                cbar = ax.figure.colorbar(out, ax=ax, label=map_label, pad=0.02)
                cbar.ax.tick_params(labelsize=fontSize)
                cbar.set_label(map_label, fontsize=fontSize)
        else:
            out = plotFunction(xToPlot, yToPlot, **kwargsTmp)
            if isinstance(out, list):
                line.append(out[0])
            elif plotFunction.__name__=="hist":
                line.append(out[2][0])
            else:
                line.append(out)
        if len(line) > line_count:
            line_plot_indices.append(i)
    
        print(f"[plotTemplate] plotFunction: {plotFunction.__name__}")
    
    # Add vertical lines
    if axvlines is not None:
        for lineConfig in axvlines:
            ax.axvline(**lineConfig)

    if axhlines is not None:
        for lineConfig in axhlines:
            ax.axhline(**lineConfig)

    # TODO: améliorer fillbetween pour qu'on lui donne juste xmin et x max et que automatiquement il fill dedans
    if axfillbetween is not None:
        for fillConfig in axfillbetween:
            cfg = dict(fillConfig)
            ymin, ymax = ax.get_ylim()          # bornes actuelles de l'axe
            if cfg.get("y1") is None:
                cfg["y1"] = ymax
            if cfg.get("y2") is None:
                cfg["y2"] = ymin
            ax.fill_between(**cfg)
            ax.set_ylim(ymin, ymax) 

    if annotations is not None:
        for annotationConfig in annotations:
            ax.annotate(**annotationConfig)

    if title is not None:
        ax.set_title(title, fontsize=fontSize)

    if isLog[0]:ax.set_xscale('log')
    if isLog[1]:ax.set_yscale('log')

    ax.set_xlabel(labelx, fontsize=fontSize)
    ax.set_ylabel(labely, fontsize=fontSize)
    ax.tick_params(axis="x", rotation=axisTicksRotation[0])
    ax.tick_params(axis="y", rotation=axisTicksRotation[1])
    ax.set_xlim([limit[0][0], limit[0][1]])
    ax.set_ylim([limit[1][0], limit[1][1]])

    line_labels = [legend[i] for i in line_plot_indices if i < len(legend) and legend[i] is not None]
    if line and line_labels:
        line_handles = [handle for handle, i in zip(line, line_plot_indices) if i < len(legend) and legend[i] is not None]
        ax.legend(line_handles, line_labels, fontsize=fontSize*0.75)


    ax.tick_params(axis="x", labelsize=fontSize)
    ax.tick_params(axis='y', labelsize=fontSize)
    ax.xaxis.set_major_formatter(StrMethodFormatter("{x:g}"))
    ax.yaxis.set_major_formatter(StrMethodFormatter("{x:g}"))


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
        saveIMG(fig, saveNamee, formatt, savePath, dpi=dpi)
    if showPlot: plt.show()
    if closeFig: plt.close(fig)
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

try:
    matplotlib.use("qtagg")
except ImportError:
    matplotlib.use("Agg")  # Repli automatique si Qt n'est pas disponible

LIST_TYPES = (list, np.ndarray, pandas.Series, tuple)

mainPathName = Path(sys.modules["__main__"].__file__).resolve()
callerPath = mainPathName.parent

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
        if isinstance(value, LIST_TYPES):
            if desiredLength<len(value):
                value=value[:desiredLength]
            elif desiredLength>len(value):
                raise IndexError(f'Wrong length for KWargs, pls keep same length or python goes boom boom: {{{key}: {value}}}')
            for i in range(0, desiredLength):
                itHasHappen=True
                if value[i] is not None:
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



def plotTemplate(x, y,
                /,
                labelx='x', labely='y',
                savePath=callerPath, saveName=None,
                *,
                xerr=None, yerr=None,
                legend=[],
                isLog:list[bool, bool]=[False, False, False],
                isHistogram=(False, False),
                isContour = False,
                separatePointsThreshold=0, fillBetweenThreshold=100, fillBetweenAlpha=0.2, binWidth=1, grids=[{'which':'major', 'axis':'both'}], limit=[[None, None],[None, None]], axisTicksRotation:list[float, float]=[0,0],
                fontSize=12,
                plotSize=[None, None], showPlot=True, closeFig=True,
                axvlines:list[dict] | None=None, axhlines:list[dict] | None=None,
                axfillbetween:list[dict] | None=None, annotations:list[dict] | None=None,
                title = None,
                # forceMultiplePlotsForUnlikelySituation = False, # si on a plusieurs x et y qui font la même taille, éviter de faire plot2D au lieux de plusieurs plot normaux
                **kwargs):

    # isHistogram:
    # 1: Utiliser histogram ou plot normal
    # 2: Utiliser bar (True, vrai histograme) ou stairs (False,)

    # if x==2Dmap and (y==None or y==list)
    # then we do a 2D graph
    # legend[0] = legende de la barre sur le côté
    # si legend[i] est None: pas de barre, si legend[i] est "" on dessine bar sans nom

    # annotate, usage:
    # annotations=[{
    #     "text": f"x2 = {x2:.6e} s",
    #     "xy": (x2, half_max),
    #     "xytext": (20, 30),
    #     "textcoords": "offset points",
    #     "arrowprops": {"arrowstyle": "->", "color": "black"},
    #     "color":"red",
    #     "fontsize": 16
    # }]

    # axfillbetween=[{
    #     "x": x_array,
    #     "y1": array, # of max
    #     "y2": 0 ou array, # of min
    #     "alphy": 0.5,
    # }]

    # axvlines_config = [
    #     {
    #         "x": ...,
    #         "ymin": 0,
    #         "ymax": 1,
    #         "color": "red",
    #         "linestyle": "--"
    #     }]

    # axhlines_config = [
    #       {
    #           "y": ...,
    #           "xmin": 0,
    #           "xmax": 1,
    #           "color": "red",
    #           "linestyle": "--"
    #       }]

    # HIDDEN KWARGS:
    # cman_norm = (min:float, max:float)   # choisir les bornes de la norm


    # Distinguish a 2D grid (two coordinate axes plus a value matrix) from
    # multiple curves (one x/y vector pair per curve).
    y = list(y) if isinstance(y, LIST_TYPES) else y


    def to_grid_map(x, y=None):
        """Retourne (xs, ys, Z), ou None si ce n'est pas une grille.
        - xs, ys : coordonnées 2D, même shape que Z (ou (ny+1, nx+1) pour des bins), ou None
        - Z : map 2D (ny, nx) (si pas de coordonnées, y devient Z)"""
        try:
            if y is None:
                Z = np.asarray(x)
                return (None, None, Z) if Z.ndim == 2 else None

            Z = np.asarray(y)

            # Cas 1 : x = (xs, ys), deux listes 1D de longueurs nx et ny, y éventuellement aplati
            if len(x) == 2 and np.ndim(x[0]) == 1 and np.ndim(x[1]) == 1:
                xs, ys = np.asarray(x[0]), np.asarray(x[1])
                nx, ny = len(xs), len(ys)
                if Z.size == nx * ny:                    # centres
                    Z = Z.reshape(ny, nx)
                elif Z.size == (nx - 1) * (ny - 1):      # bins (+1)
                    Z = Z.reshape(ny - 1, nx - 1)
                else:
                    return None
                xx, yy = np.meshgrid(xs, ys)             # indexing="xy" -> shape (ny, nx)
                return xx, yy, Z

            # Cas 2 : x = (xx, yy) du meshgrid, ou x = tableau 2D
            x = np.asarray(x)
            if x.ndim == 3 and x.shape[0] == 2:
                xx, yy = x[0], x[1]
                n, m = xx.shape
                if Z.ndim == 2 and Z.shape in {(n, m), (n-1, m-1), (n-1, m), (n, m-1)}:
                    return xx, yy, Z
            # elif x.ndim == 2 and Z.ndim == 2 and Z.shape in {x.shape, (x.shape[0]-1, x.shape[1]-1)}:
            else:
                return None                     # x 2D sans coordonnées exploitables
        except (ValueError, TypeError):
            pass
        return None

    def is_grid_map(x, y=None):
        return to_grid_map(x, y) is not None

    # test_1x = np.array([[1,2],[1,2]])
    # test_1y = np.array([[0,0],[1,1]])
    # print(is_grid_map(test_1x, test_1y))
    # test_2x = np.array([[1,2],[2,3]])
    # test_2y = None
    # print(is_grid_map(test_2x, test_2y))
    # test_3x = np.array([[1,2,3],[4,5,6],[1,2,3]])
    # test_3y = np.array([[1,2],[3,4]])
    # print(is_grid_map(test_3x, test_3y))
    # test_4x = np.array([[1,2],[4,5],[2,3]])
    # test_4y = np.array([[1,2],[3,4]])
    # print(is_grid_map(test_4x, test_4y))
    # test_5x = [[1,2],[1]]
    # test_5y = [[1,2],[3]]
    # print(is_grid_map(test_5x, test_5y))
    # test_6x = np.array([1,2])
    # test_6y = np.array([1,2])
    # print(is_grid_map(test_6x, test_6y))
    # test_7x = np.array([[1,2,3,4,5], [1,2,3,4,5]])
    # test_7y = np.array([1,2,3,4,5]*5)
    # print(is_grid_map(test_7x, test_7y))

    isSingleGridMap = is_grid_map(x, y)
    # Keep None entries in multi-series input so x/y/legend indices stay aligned.
    isYListOfList = (
        not isSingleGridMap
        and (y is not None)
        and any(isinstance(value, LIST_TYPES) for value in y if value is not None)
    )


    # Nettoyage:
    # Si plusieurs graphes: on retire ceux qui ont une entrée x None et le y correspondant
    # Pour le reste, on transforme les entrées en liste
    if is_grid_map(x, y):                 # un seul graphe 2D : pas touche
        pass
    elif isYListOfList:                   # Si list of list, on retire les graphes en None
        if y is None:
            x = [xi for xi in x if xi is not None]
        else:
            pairs = [(xi, yi) for xi, yi in zip(x, y) if xi is not None]
            x = [xi for xi, _ in pairs]
            y = [yi for _, yi in pairs]
    else:                                 # on transform x en liste (si c'est un pd.Series par exemple)
        x = list(x)
        if y is not None:
            y = list(y)


    legend = list(legend) if isinstance(legend, LIST_TYPES) else [legend]

    fig, ax=plt.subplots(figsize=(6.4 * (1 if plotSize[0] is None else plotSize[0]), 4.8 * (1 if plotSize[1] is None else plotSize[1])))
    line=[]

    # Check si c'est un ou plusieurs graphes
    '''
    on check y car dans le cas 2D on a x= (..., ...) et y=...
    '''
    hasErrors=[not(xerr is None), not(yerr is None)]
    
    # Check si taille x = taille xerr
    for i, axxis in enumerate([{'x':[x, xerr]}, {'y':[y,yerr]}]):
        key, value = list(axxis.keys())[0], list(axxis.values())[0]
        if hasErrors[i] and len(value[0])!=len(value[1]): raise IndexError(f"plotTemplate : len({key}) must equal len({key}err) # add None if needed")

    ##
    # CODE BEING TESTED: cas avec un seul element
    ##
    x_list = x if isYListOfList else [x]
    y_list = y if isYListOfList else [y]
    xerr_list = xerr if isYListOfList else [xerr]
    yerr_list = yerr if isYListOfList else [yerr]

    if isYListOfList and len(x_list) != len(y_list):
        raise ValueError("plotTemplate : x and y must contain one entry per plot")

    gridMaps = [is_grid_map(x_values, y_values) for x_values, y_values in zip(x_list, y_list)]

    if sum(gridMaps)>=2:
        # raise TypeError("[plotTemplate] : it looks like you are trying to plot multiple 2Dmaps on the same plot, cmon man, what are you doing ???")
        print("[plotTemplate] It looks like you are trying to plot multiple 2Dmaps on the same plot, please be carefull on those dangerous lands")

    # Si on a une gridMaps dans les x values, alors les kwargs sont spécifique à chaque "plot.line"
    if any(gridMaps) and len(gridMaps)!=1 and not all(isinstance(val, LIST_TYPES) for val in kwargs.values()):
        raise KeyError("plotTemplate : It looks like you are trying to plot a 2Dmap with other lines types, please care that the kwargs are all designed as list with None values for each plot that does not have it in its function definition.")

    # Extract kwargs once
    kwargs_list = extractKWArgs(len(y_list), **kwargs) if isYListOfList else [kwargs]

    # See if isHistogram is list of (bool, bool)
    isHistogramPerPlot = isinstance(isHistogram[0], LIST_TYPES)
    if isHistogramPerPlot and len(isHistogram) < len(x_list):
        raise ValueError("plotTemplate : isHistogram must contain one boolean per plot")
    # See if isContour is list of (bool, bool)
    isContourPerPlot = isinstance(isContour, LIST_TYPES)
    if isContourPerPlot and len(isContour) < len(x_list):
        raise ValueError("plotTemplate : isContour must contain one boolean per plot")

    # See if other lists are the same length as the number of plots
    def perPlotValues(value, name):
        if isinstance(value, LIST_TYPES):
            if len(value) < len(x_list):
                raise ValueError(f"plotTemplate : {name} must contain one value per plot")
            return list(value)
        return [value] * len(x_list)
    fillBetweenThresholds = perPlotValues(fillBetweenThreshold, 'fillBetweenThreshold')
    fillBetweenAlphas = perPlotValues(fillBetweenAlpha, 'fillBetweenAlpha')

    # If x_axis is strings -> use the same categories for every plot.
    first_x = next((values for values in x_list if values is not None), None)
    if first_x is not None and len(first_x) > 0 and isinstance(first_x[0], str):
        if not all(lst == first_x for lst in x_list):
            raise KeyError("plotTemplate : x lists must be the same if used with str")
        plt.xticks(ticks=range(len(first_x)), labels=first_x)

    # We plot per graph
    def is_it_square(matrix):
        if matrix is None or not isinstance(matrix, LIST_TYPES):
            return False
        return all(isinstance(row, LIST_TYPES) and len(row) == len(matrix)for row in matrix)


    # TODO implémenter l'utilisation d'histogrammes si on donne les edges
    
    line_plot_indices = []
    for i in range(len(y_list)):
        # Get kwargs for this line
        kwargsTmp = kwargs_list[i][0] if isYListOfList else kwargs.copy()

        is2Dmap = gridMaps[i] or (
            y_list[i] is None and is_it_square(x_list[i])
        )
        hasExtraEdge = (
            not is2Dmap
            and y_list[i] is not None
            and len(x_list[i]) == len(y_list[i]) + 1
        )
        hasIncompatibleLengths_exceptOne = (
            not is2Dmap
            and y_list[i] is not None
            and len(x_list[i]) != len(y_list[i])
            and not hasExtraEdge
        )

        histogramRequested     = bool(isHistogram[i][0]) if isHistogramPerPlot else isHistogram[0]
        trueHistogramRequested = bool(isHistogram[i][1]) if isHistogramPerPlot else isHistogram[1]
        useHistogram           = histogramRequested or bool(hasIncompatibleLengths_exceptOne)
        contourRequested       = bool(isContour[i]) if isContourPerPlot else isContour

        if is2Dmap:
            # xs, ys : coordonnées 2D (même shape que Z, ou +1 pour des bins) ou None
            xxs, yys, Z = to_grid_map(x_list[i], y_list[i])

            if xxs is None:                                   # pas de coordonnées
                plotFunction = ax.contour if contourRequested else ax.imshow
                xyToPlot, zToPlot = None, Z                   # valeurs seules
            else:
                if contourRequested:
                    plotFunction = ax.contour
                    if xxs.shape != Z.shape:                  # bins -> centres 2D (contour les exige)
                        xxs = 0.25 * (xxs[1:, 1:] + xxs[:-1, 1:] + xxs[1:, :-1] + xxs[:-1, :-1])
                        yys = 0.25 * (yys[1:, 1:] + yys[:-1, 1:] + yys[1:, :-1] + yys[:-1, :-1])
                else:
                    plotFunction = ax.pcolormesh
                xyToPlot, zToPlot = (xxs, yys), Z
        elif hasIncompatibleLengths_exceptOne:
            plotFunction = ax.hist
            yToPlot = x_list[i]
            xToPlot = y_list[i]
            kwargsTmp["rwidth"]=binWidth
        elif hasExtraEdge or useHistogram: # Si on veut histogram et len x == len y, ou automatiquement histogram si len x=len y+1
            x_edges = np.asarray(x_list[i])
            if hasExtraEdge:
                widths = np.diff(x_edges)
                x_centers = mean_array(x_edges, isLog=isLog[0]) # On prend le milieu de chaque bin
            else: # len x == len y
                x = np.asarray(x_edges, dtype=float)  # longueur N
                diff = np.diff(x)
                x_edgesOfBins = np.empty(len(x) + 1, dtype=float)
                x_edgesOfBins[1:-1] = 0.5 * (x[:-1] + x[1:])
                x_edgesOfBins[0] = x[0] - 0.5 * diff[0]
                x_edgesOfBins[-1] = x[-1] + 0.5 * diff[-1]
                x_centers=mean_array(x_edgesOfBins, isLog=isLog[0])
                widths = np.diff(x_edgesOfBins)

            if useHistogram:
                if trueHistogramRequested:
                    plotFunction = ax.bar
                    xToPlot, yToPlot = doNeedToTakeOutPoints(x_centers, y_list[i], separatePointsThreshold)
                    kwargsTmp["width"] = widths - np.min(widths) * (1 - binWidth)
                else:
                    plotFunction = ax.stairs
                    if hasExtraEdge:
                        yToPlot, xToPlot = x_list[i], y_list[i]
                    else:
                        yToPlot, xToPlot = x_edgesOfBins, y_list[i]
            else:
                # Si len_x=len_y+1 mais qu'on demande pas d'histograme:
                plotFunction = ax.errorbar if any(hasErrors) else ax.plot
                xToPlot, yToPlot = doNeedToTakeOutPoints(x_centers, y_list[i], separatePointsThreshold)
        else:
            plotFunction = ax.errorbar if any(hasErrors) else ax.plot
            xToPlot, yToPlot = doNeedToTakeOutPoints(x_list[i], y_list[i], separatePointsThreshold)

        # Si errorbar a trop de points, on fait un fill between
        useFillBetween = (
            not useHistogram
            and not is2Dmap
            and fillBetweenThresholds[i] is not None
            and len(yToPlot) >= fillBetweenThresholds[i]
            and yerr_list is not None
            and yerr_list[i] is not None
            and (xerr_list is None or xerr_list[i] is None)
        )
        # TODO voir dessous comment c'est utilisé le fill_between
        if useFillBetween:
            plotFunction = ax.fill_between

        line_count = len(line)

        # Add error bars if present
        for j, (key, err_list) in enumerate([('x', xerr_list), ('y', yerr_list)]):
            if not is2Dmap and hasErrors[j] and err_list[i] is not None:
                kwargsTmp[f'{key}err'] = err_list[i]

        # print(f"[Debug] {plotFunction.__name__}")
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
        # elif useHistogram and not hasExtraEdge and not is2Dmap: # TODO
        # elif plotFunction.__name__=="hist": # TODO
        #     out = plotFunction(yToPlot, **kwargsTmp)
        #     line.append(out[2][0])
        elif is2Dmap:
            # axe z en log
            norm = kwargsTmp.pop("cman_norm", None)
            if norm is None and (len(isLog) == 3 and (isinstance(isLog[2], LIST_TYPES) and isLog[2][i]) or (not isinstance(isLog[2], LIST_TYPES) and isLog[2])):
                vmin = zToPlot.min() if not np.isclose(zToPlot.min(), 0.0) else zToPlot.max() * 1e-6
                norm = matplotlib.colors.LogNorm(vmin=vmin, vmax=zToPlot.max())
            elif norm is not None:
                if not isinstance(norm, LIST_TYPES) or any([element is None for element in norm]):
                    raise ValueError(f"Bro, cman_norm should be a list of two elements: {norm}")
                vmin = norm[0] if not np.isclose(zToPlot.min(), 0.0) else norm[1] * 1e-6
                norm = matplotlib.colors.LogNorm(vmin=vmin, vmax=norm[1])

            if xyToPlot is None:                      # pas de coordonnées : imshow(Z) / contour(Z)
                out = plotFunction(zToPlot, norm=norm, **kwargsTmp)
            else:
                out = plotFunction(*xyToPlot, zToPlot, norm=norm, **kwargsTmp)

            if i < len(legend) and legend[i] is not None: # Pas de cbar si legend[i] est None
                map_label = legend[i] if legend[i] else None # Si string pas vide
                # cbar = ax.figure.colorbar(out, ax=ax, label=map_label)
                cbar = ax.figure.colorbar(out, ax=ax, label=map_label, pad=0.02)
                cbar.ax.tick_params(labelsize=fontSize)
                cbar.set_label(map_label, fontsize=fontSize)
        else:
            out = plotFunction(xToPlot, yToPlot, **kwargsTmp)
            if isinstance(out, list):
                line.append(out[0])
            elif plotFunction.__name__=="hist":
                line.append(out[2][0])
            else:
                line.append(out)
        if len(line) > line_count:
            line_plot_indices.append(i)
    
        print(f"[plotTemplate] plotFunction: {plotFunction.__name__}")
    
    # Add vertical lines
    if axvlines is not None:
        for lineConfig in axvlines:
            ax.axvline(**lineConfig)

    if axhlines is not None:
        for lineConfig in axhlines:
            ax.axhline(**lineConfig)

    # TODO: améliorer fillbetween pour qu'on lui donne juste xmin et x max et que automatiquement il fill dedans
    if axfillbetween is not None:
        for fillConfig in axfillbetween:
            ax.fill_between(**fillConfig)

    if annotations is not None:
        for annotationConfig in annotations:
            ax.annotate(**annotationConfig)

    if title is not None:
        ax.set_title(title, fontsize=fontSize)

    if isLog[0]:ax.set_xscale('log')
    if isLog[1]:ax.set_yscale('log')

    ax.set_xlabel(labelx, fontsize=fontSize)
    ax.set_ylabel(labely, fontsize=fontSize)
    ax.tick_params(axis="x", rotation=axisTicksRotation[0])
    ax.tick_params(axis="y", rotation=axisTicksRotation[1])
    ax.set_xlim([limit[0][0], limit[0][1]])
    ax.set_ylim([limit[1][0], limit[1][1]])

    line_labels = [
        legend[i] for i in line_plot_indices
        if i < len(legend) and legend[i] is not None
    ]
    if line and line_labels:
        line_handles = [
            handle for handle, i in zip(line, line_plot_indices)
            if i < len(legend) and legend[i] is not None
        ]
        ax.legend(line_handles, line_labels, fontsize=fontSize*0.75)


    ax.tick_params(axis="x", labelsize=fontSize)
    ax.tick_params(axis='y', labelsize=fontSize)
    ax.xaxis.set_major_formatter(StrMethodFormatter("{x:g}"))
    ax.yaxis.set_major_formatter(StrMethodFormatter("{x:g}"))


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
    if closeFig: plt.close(fig)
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
