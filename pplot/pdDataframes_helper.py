import re
import ast

# print('[pdDataframes_helper:] TODO améliorer la fonction pour litteral eval')

def df_stringToLiteraleval(df):
    def safe_literal_eval(x):
        if isinstance(x, str):
            # remove np.float64(...) using regex
            x_clean = re.sub(r'np\.float64\(([^)]+)\)', r'\1', x)
            try:
                return ast.literal_eval(x_clean)
            except (ValueError, SyntaxError):
                return x
        else:
            return x

    for col in df.columns:
        df[col] = df[col].apply(safe_literal_eval)

    #     print(type(df.loc[0,col]))
    #     print(df.loc[0,col])
    # print(df.columns)

    return df
