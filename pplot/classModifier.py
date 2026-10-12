import pandas as pd  # type: ignore[misc]
import re
import enum
from . import common as cmn



# ========================= GENERAL WAY TO ADD A METHOD ===================== MONKEY PATCHING (better than accessor for panda (because accessor shouldn't be able to modify the object))
# # Ok car python transforme element.method(param) en method(element, param)
# def my_custom_method(self, param1, param2=None):
#     # Truc bidule
#     return self.copy()

# # Add the method to DataFrame class
# pd.DataFrame.my_custom_method = my_custom_method




# ============================================================================================


class UnreadFileError(Exception):

    def __init__(self, fileName:str):
        self.message = "File cannot be read by this program: "+fileName
        super().__init__(self.message)




# ======================== DATATYPE : 0 1 2 3 ==========================

class QualityStatus(enum.Enum):
    Unknown=0
    Ok=1
    Warning=2
    Danger=3





# ======================== PANDAS ==========================
# useage : df.custom.append()


@pd.api.extensions.register_dataframe_accessor("custom")
class CustomAccessor:
    def __init__(self, pandas_obj):
        self._obj=pandas_obj
    
    def append(self, newValues, inplace=True):
        if inplace:
            target = self._obj
        else:
            target = self._obj.copy()
        
        # Handle different input types
        if isinstance(newValues, dict):
            # If dict, use column names as keys
            target.loc[len(target)] = newValues
        elif isinstance(newValues, (list, tuple)):
            # If list/tuple, assume same order as columns
            if len(newValues) != len(target.columns):
                raise ValueError(f"Expected {len(target.columns)} values, got {len(newValues)}")
            target.loc[len(target)] = newValues
        elif isinstance(newValues, pd.Series):
            # If Series, use its index/values
            target.loc[len(target)] = newValues
        else:
            raise TypeError("newValues must be dict, list, tuple, or Series")
        
        return target

    def keepMax(self, columnName, inplace=True):
            if inplace:
                target = self._obj
            else:
                target = self._obj.copy()

            if self._obj[columnName].empty:
                return target

            print("target before ", target[['FoundNumber', 'ConfidenceNumber']])
            print(columnName)
            max_idx = target[columnName].idxmax()
            print(max_idx)
            result = target.loc[[max_idx]]
            print("result ", result[['FoundNumber', 'ConfidenceNumber']])
            
            if inplace:
                # Clear the original DataFrame and update it with the result
                target.drop(target.index, inplace=True)
                target.loc[max_idx] = result.iloc[0]
                print("target after ", result[['FoundNumber', 'ConfidenceNumber']])
                return target
            else:
                return result

    def findElementsWithOnlyDigits(self, columnName, inplace=True):
        pattern = re.compile(r'^([A-Z]{0,2}\d+.*)$')
        
        # Filter rows that match the pattern Returns a boolean Series of the same length as the original column
        # True where the pattern matches, False where it doesn't
        mask = (self._obj[columnName].astype(str).str.match(pattern, na=False))
        
        if not mask.any():
            return pd.DataFrame(columns=self._obj.columns)  # Return empty DataFrame if no matches
        
        # Get the filtered DataFrame
        result = self._obj[mask].copy(deep=False)

        result[columnName] = result[columnName].str.extract(r'(\d+)')[0]
        
        if inplace:
            # Update the original DataFrame
            self._obj.drop(self._obj.index, inplace=True)
            for idx, row in result.iterrows():
                self._obj.loc[idx] = row
            return self._obj
        else:
            return result.reset_index(drop=True)

    def individualValuesList(self, columnName):
        try:
            return self._obj[columnName].drop_duplicates().tolist()
        except Exception as e:
            cmn.errorTypes(e, KeyError, f'{e} not in {self._obj.columns}', 'class CustomAccessor; individualValuesList', doAskContinue=[True, ''])
