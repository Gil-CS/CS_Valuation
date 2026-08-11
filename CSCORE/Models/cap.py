"""
CAP model calculations

Assumptions:
1. An exit event is expected within `t` years.
2. All vested ESOP will be exercised when in the money, given an exit event.
3. No further financing rounds are expected until the exit event.
"""

import os
from pathlib import Path
from typing import Any, Dict, Iterable, List, Tuple, Union

import matplotlib.backends.backend_pdf
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.optimize import fsolve

from CSCORE.Charts import charts as chrt
from CSCORE.AnalyticalModels import closed_form as cf


def get_breaks(CAP: pd.DataFrame, return_as_series: bool=True) -> Union[pd.Series, np.ndarray]:
    """Build the breaks out of a CAP table.

    Args:
        CAP (pd.DataFrame): capital structure.
        return_as_series (bool, optional): if True, returns the breaks as a pd.Series, names as index. Defaults to True.

    Returns:
        Union[np.ndarray, pd.Series]: the structural model breaks.
    """
    zero = list(CAP.index).index("Ordinary shares")
    breaks = []

    # preference breaks
    breaks.append(CAP['Preference'].iloc[0])
    for i in range(1, zero):
        if CAP['Rank'].iloc[i] > CAP['Rank'].iloc[i-1]:  # new break
            breaks.append(breaks[-1] + CAP['Preference'].iloc[i])
        else:  # add to current break
            breaks[-1] += CAP['Preference'].iloc[i]

    # upside breaks
    CAP_s = CAP.sort_values('Conversion price')
    Q = CAP_s['Q'].iloc[0]
    conv_price = CAP_s['Conversion price']
    for i in range(1, len(CAP)):
        if conv_price.iloc[i] > conv_price.iloc[i-1]:
            breaks.append(breaks[-1] + Q * (conv_price.iloc[i]-conv_price.iloc[i-1]))
        Q += CAP_s['Q'].iloc[i]

    breaks = np.array(breaks)
    if return_as_series:
        names = breaks_names(CAP)
        breaks = pd.Series(index=names, data=breaks)

    return breaks

def breaks_names(CAP: pd.DataFrame) -> List[str]:
    """Create a list of breaks names, fitting to the CAP structure breaks.

    Args:
        CAP (pd.DataFrame): capital structure.

    Returns:
        List[str]: breaks names.
    """
    zero = list(CAP.index).index("Ordinary shares")
    rank_zero = CAP.at['Ordinary shares', 'Rank']

    # preference breaks
    breaks_cols = []
    breaks_cols.append(CAP.index[0])
    for i in range(1, zero):
        if CAP['Rank'].iloc[i] > CAP['Rank'].iloc[i-1]:  # new break
            breaks_cols.append(CAP.index[i])
        else:  # add to current break
            breaks_cols[-1] = breaks_cols[-1]+'/'+CAP.index[i]

    # upside breaks
    CAP_s = CAP.sort_values('Conversion price')
    conv_price = CAP_s['Conversion price']
    for i in range(1, len(CAP)):
        if conv_price.iloc[i] > conv_price.iloc[i-1]:
            if CAP_s['Rank'].iloc[i] < rank_zero:
                breaks_cols.append(CAP_s.index[i]+' to ordinary')
            else:
                breaks_cols.append(CAP_s.index[i])
        elif conv_price.iloc[i] > 0:
            breaks_cols[-1] = breaks_cols[-1]+'/'+CAP_s.index[i]

    return breaks_cols

def get_weights(CAP: pd.DataFrame,
                breaks: Union[pd.Series, np.ndarray],
                return_as_df: bool=True) -> Union[pd.DataFrame, np.ndarray]:
    """Build the value distribution (weights) for a structural model.

    Args:
        CAP (pd.DataFrame): capital structure.
        breaks (Union[pd.Series, np.ndarray]): breaks of the structural model.
        return_as_df (bool, optional): Return the output as a DataFrame with index of CAP.index, columns of breaks.
        Defaults to True.

    Returns:
        Union[pd.DataFrame, np.ndarray]: distribution of value among all claims for the structural model.
    """
    weights = np.zeros((len(CAP), breaks.shape[0]+1))
    rank_zero = CAP.at['Ordinary shares', 'Rank'].astype(int)
    claim_to_iloc = pd.Series(index=CAP.index, data=range(len(CAP.index)))

    # preference breaks
    for i in range(rank_zero-1):
        claims_mask = CAP['Rank'] == i+1
        weights[claims_mask.values, i] = CAP.loc[claims_mask, 'Preference'] / CAP.loc[claims_mask, 'Preference'].sum()

    # upside breaks
    CAP_sorted = CAP.sort_values('Conversion price')
    col = rank_zero-1
    for i in range(1, len(CAP_sorted)):
        if CAP_sorted['Conversion price'].iloc[i] > CAP_sorted['Conversion price'].iloc[i-1]:
            claims = CAP_sorted.index[:i]
            sum_claims = CAP_sorted.loc[claims, 'Q'].sum()
            weights[claim_to_iloc[claims].values, col] = CAP_sorted.loc[claims, 'Q'] / sum_claims
            col += 1

    sum_claims = CAP_sorted['Q'].sum()
    weights[claim_to_iloc.values, -1] = CAP_sorted.loc[CAP.index, 'Q'] / sum_claims

    if return_as_df:
        breaks_cols = breaks_names(CAP)
        weights = pd.DataFrame(index=CAP.index, columns=breaks_cols+['$\infty$'], data=weights)

    return weights

def get_pv(breaks: np.ndarray,
           V: Union[np.ndarray, float],
           sigma: Union[np.ndarray, float],
           r: Union[np.ndarray, float],
           t: Union[np.ndarray, float],
           div: Union[np.ndarray, float]) -> np.ndarray:
    """Get the fair value of each breaks segment.

    Args:
        breaks (np.ndarray): structural model breaks.
        V (Union[np.ndarray, float]): Value(s) of the firm.
        sigma (float): volatility.
        r (float): risk free rate.
        t (float): time until exit event.
        div (float): dividend yield.

    Returns:
        np.ndarray: fair value of each breaks segment (shape `len(breaks)+1`).
    """
    pv = np.zeros((len(breaks)+1))

    pv[0] = breaks[0] * np.exp(-r*t) - cf.bsm_put(V, breaks[0], t, r, sigma, div)
    for i in range(1, len(breaks)):
        pv[i] = cf.bsm_call(V, breaks[i-1], t, r, sigma, div) - cf.bsm_call(V, breaks[i], t, r, sigma, div)
    pv[-1] = cf.bsm_call(V, breaks[-1], t, r, sigma, div)

    return pv

def get_fv(breaks: np.ndarray, V: Union[np.ndarray, float]) -> np.ndarray:
    """Calculate the future value of each segment.

    Args:
        breaks (np.ndarray): structural model breaks.
        V (Union[np.ndarray, float]): value(s) of the firm.

    Returns:
        np.ndarray: future value(s) of each segment of the firm. Shape `(len(breaks)+1, len(V))`
    """
    fv = []

    fv.append(np.minimum(V, breaks[0]))
    for i in range(1, len(breaks)):
        fv.append(np.maximum(V-breaks[i-1], 0) - np.maximum(V-breaks[i], 0))
    fv.append(np.maximum(V-breaks[-1], 0))

    return np.array(fv)

def get_claim_values(CAP: pd.DataFrame, weights: Union[pd.DataFrame, np.ndarray], pv: np.ndarray) -> pd.DataFrame:
    """Calculate the fair value of each claim.

    Args:
        CAP (pd.DataFrame): capital structure.
        weights (Union[pd.DataFrame, np.ndarray]): weights of claims in each segment.
        pv (np.ndarray): fair value of each segment.

    Returns:
        pd.DataFrame: fair value of each claim. `index=CAP.index, columns=['Total value', 'Q', 'Per unit value']`
    """
    fair_value = pd.DataFrame(index=CAP.index)
    fair_value['Total value'] = np.dot(weights, pv)
    fair_value['Q'] = CAP['Q']
    fair_value['Per unit value'] = fair_value['Total value'] / fair_value['Q']

    return fair_value

def get_segments(weights: Union[pd.DataFrame, np.ndarray], pv: np.ndarray) -> Union[pd.DataFrame, np.ndarray]:
    """Get the value distribution (as values, not fractions) between the claims for each segment.

    Args:
        weights (Union[pd.DataFrame, np.ndarray]): weights of claims in each segment.
        pv (np.ndarray): fair value of each segment.

    Returns:
        Union[pd.DataFrame, np.ndarray]: type and shape as `weights`, value of claims in each segment.
    """
    return weights * pv.reshape(1, -1)

def _f_to_solve(y: Union[np.ndarray, Iterable[np.ndarray]],
               CAP: pd.DataFrame,
               transaction: pd.DataFrame,
               sigma: float,
               rf: float,
               t: float,
               div: float) -> Union[np.ndarray, Iterable[np.ndarray]]:
    """function to solve with solver. There are 2 cases:
    1. If CAP contains `'s'` for conversion prices, then there are claims with conversion price of the future ordinary
    share price. Expect `y` to be iterable of length 2, with the the firm value(s) and future share price(s).
    2. No `'s'` in `CAP['Conversion price']` - `y` is expected to be the firm value(s).

    Args:
        y (Union[float, Iterable[float]]): either the guess of firm value(s) or firm value(s) and future share price(s).
        CAP (pd.DataFrame): capital structure.
        transaction (pd.DataFrame): transactions queried. index as claims, and `columns=['Q', 'PPS']` of the
        transaction that happened.
        sigma (float): volatility.
        rf (float): risk free rate.
        t (float): time to exit.
        div (float): dividend yield.

    Returns:
        Union[float, Iterable[float]]: the error between the given `y` guesses and calculated guesses.
    """
    CAP = CAP.copy()
    mask = CAP['Conversion price'] == 's'
    if mask.any():  # Force new strike price to s
        v, s = y[0], y[1]
        CAP.loc[mask, 'Conversion price'] = s
        CAP['Conversion price'] = CAP['Conversion price'].astype(float)
    else:
        v = y[0]

    breaks = get_breaks(CAP, return_as_series=False)
    weights = get_weights(CAP, breaks, return_as_df=False)
    Pv = get_pv(breaks, v, sigma, rf, t, div)
    claim_values = get_claim_values(CAP, weights, Pv)
    calc_transaction = (transaction['Q'] * claim_values.loc[transaction.index, 'Per unit value']).sum()
    actual_transaction = (transaction['Q'] * transaction['PPS']).sum()

    if mask.any():
        calc_s = claim_values.loc['Ordinary shares', 'Per unit value']
        y_error = np.array([actual_transaction - calc_transaction, s - calc_s])
    else:
        y_error = actual_transaction - calc_transaction

    return y_error

def run_model(CAP: pd.DataFrame,
              transaction: pd.DataFrame,
              y0: Union[np.ndarray, Iterable[np.ndarray]],
              sigma: float,
              rf: float,
              t: float,
              div: float) -> Tuple:
    """Run the structural model and calculate the updated CAP table, the claim's values and the firm's value.
    There are 2 cases:
    1. If CAP contains `'s'` for conversion prices, then there are claims with conversion price of the future ordinary
    share price. Expect `y` to be iterable of length 2, with the the firm value(s) and future share price(s).
    2. No `'s'` in `CAP['Conversion price']` - `y` is expected to be the firm value(s).

    Args:
        CAP (pd.DataFrame): capital structure
        transaction (pd.DataFrame): transactions queried. index as claims, and `columns=['Q', 'PPS']` of the
        transaction that happened.
        y0 (Union[np.ndarray, Iterable[np.ndarray]]): either the guess of firm value(s)
                                                      or firm value(s) and future share price(s).
        sigma (float): volatility.
        rf (float): risk free rate.
        t (float): time to exit.
        div (float): dividend yield.

    Returns:
        Tuple: tuple with 3 elements:
        1. Updated capital table.
        2. claims values.
        3. firm value found.
    """
    y_found = fsolve(_f_to_solve, y0, args=(CAP, transaction, sigma, rf, t, div))
    mask = CAP['Conversion price'] == 's'
    if mask.any():
        assert y_found.shape[0] == 2
        y_found, s_found = y_found[0], y_found[1]
        CAP.loc[mask, 'Conversion price'] = s_found
        CAP['Conversion price'] = CAP['Conversion price'].astype(float)
    else:
        y_found = y_found.item()  # y_found is np.ndarray with 1 item

    breaks = get_breaks(CAP, return_as_series=False)
    weights = get_weights(CAP, breaks, return_as_df=False)
    pv = get_pv(breaks, y_found, sigma, rf, t, div)
    claim_values = get_claim_values(CAP, weights, pv)

    return CAP, claim_values, y_found

def calc_cap_structure(CAP: pd.DataFrame,
                       transaction: pd.DataFrame,
                       hyperparams_in: pd.DataFrame,
                       save_dir: Union[str, os.PathLike]) -> Tuple:
    """Calculate the claims values of a firm, given a specific transaction and a capital structure table.

    Args:
        CAP (pd.DataFrame): capital structure table.
        transaction (pd.DataFrame): last relevant transaction. index as claims, and `columns=['Q', 'PPS']`.
        hyperparams_in (pd.DataFrame): input hyperparameters. Needed column - `'Value'.
        Needed index - `['Denomination', 'Volatility', 'Time', 'Dividend']`
        save_dir (Union[str, os.PathLike]): directory to save calculation outputs, validation file and charts.

    Returns:
        Tuple: tuple with 3 elements:
        1. Updated capital table.
        2. claims values.
        3. hyper parameters used (including risk free rate).
    """
    save_dir = Path(save_dir)
    # Create first guess for total company value, and if needed, for share price.
    s_guess = CAP['Conversion price'].iloc[0]
    v_guess = s_guess * CAP['Q'].sum(skipna=True)
    if (CAP['Conversion price'] == 's').any():
        first_guess = np.array((v_guess, s_guess))
    else:
        first_guess = np.array(v_guess)

    valuation_date = pd.Timestamp(hyperparams_in.at['Valuation date', 'Value'])
    denomination = hyperparams_in.at['Denomination', 'Value']
    sigma = hyperparams_in.at['Volatility', 'Value']
    t = hyperparams_in.at['Time', 'Value']
    div = hyperparams_in.at['Dividend', 'Value']
    # rf = dio.get_rfs(t, denomination, valuation_date)  # the relevant rf
    rf = 0.05 # TEMPORARY FIX - TODO: remove this line and uncomment the line above

    new_CAP, claim_values, V_found = run_model(CAP, transaction, first_guess, sigma, rf, t, div)
    claim_values['Q'] = claim_values['Q'].astype(float)

    hyperparams = (pd.DataFrame(
        columns=['Parameter', 'Value', 'Source'],
        data=[['Valuation date', valuation_date, 'The company'],
              ['Volatility', sigma, 'Sample peers'],
              ['Risk free', rf, f'{denomination} Treasuries'],
              ['Div', div, 'Internal assumption'],
              ['T', t, 'The company']])
                   .set_index('Parameter'))

    _create_charts_for_report(CAP, save_dir)

    total_value = claim_values['Total value'].sum()
    _validate(CAP=new_CAP,
             pdf_save_path=Path(save_dir) / 'validation.pdf',
             V_found=V_found,
             total_value=total_value,
             sigma=sigma,
             rf=rf,
             t=t,
             div=div)

    return new_CAP, claim_values, hyperparams

def _create_charts_for_report(CAP: pd.DataFrame, save_dir: Union[str, os.PathLike]):
    """Create claims and ordinary shares vs firm value charts and save to dir.

    Args:
        CAP (pd.DataFrame): capital structure table.
        save_dir (Union[str, bytes, os.PathLike]): save directory.
    """
    breaks = get_breaks(CAP, return_as_series=False)
    firm_value = np.linspace(0, breaks.max() * 1.2, 5000)
    weights = get_weights(CAP, breaks, return_as_df=False)  # shape (CAP.index, breaks+1)
    fv = get_fv(breaks, firm_value)  # shape (breaks+1, len(V))
    claim_values = pd.DataFrame(np.matmul(weights, fv), index=CAP.index)

    chrt.multiple_claims_vs_firmvalue(CAP, firm_value, claim_values, save_dir, height=20, res_increase=5)

def _validate(CAP: pd.DataFrame,
              pdf_save_path: Union[str, os.PathLike],
              V_found: float,
              total_value: float,
              sigma: float,
              rf: float,
              t: float,
              div: float):
    """Create a validation file and save it to disk.
    The file includes the calculated value of the company and the difference with respect to sum of all claims,
    breaks, weights, segments, and charts of each claim per unit value, compared with ordinary share, and firm value.

    Args:
        CAP (pd.DataFrame): capital structure table
        pdf_save_path (Union[str, os.PathLike]): path to save pdf validation file.
        V_found (float): firm value found.
        total_value (float): sum of all claims found.
        sigma (float): volatility.
        rf (float): risk free rate.
        t (float): time to exit.
        div (float): dividend yield.
    """
    pdf = matplotlib.backends.backend_pdf.PdfPages(pdf_save_path)
    def float_format(x):
        return f'{x:,.1f}' if (1<x) & (x<1000) else f'{x:,.0f}' if x>=1000 else f'{x:.2%}' if x != 0 else '.'

    # V found vs total value calculated with get_pv
    v_and_errors = pd.DataFrame(index=['V found', 'Total value', 'Abs difference', 'Relative diff'], columns=[''])
    v_and_errors.at['V found', ''] = V_found
    v_and_errors.at['Total value', ''] = total_value
    v_and_errors.at['Abs difference', ''] = np.abs(V_found - total_value)
    v_and_errors.at['Relative diff'] = (V_found / total_value - 1)

    # Segments dataframe, as image
    breaks = get_breaks(CAP, return_as_series=True)
    weights = get_weights(CAP, breaks, return_as_df=True)
    pv = get_pv(breaks, total_value, sigma, rf, t, div)
    segments = get_segments(weights, pv)

    breaks = breaks.to_frame().transpose()
    weights_total = weights.sum(0)
    weights.loc['Total->'] = weights_total
    segments_total_0 = segments.sum(0)
    segments_total_1 = segments.sum(1)
    segments.loc['Total->'] = segments_total_0
    segments['Total->'] = segments_total_1.to_list() + [segments_total_0.sum()]

    for df in [v_and_errors, breaks, weights, segments]:
        df = df.applymap(float_format)
        f, ax = plt.subplots(figsize=(10, 6))
        # hide axes
        f.patch.set_visible(False)
        ax.axis('off')
        ax.axis('tight')
        mpl_table = ax.table(cellText=df.to_numpy(), rowLabels=df.index, colLabels=df.columns, loc='center')
        for k, cell in  mpl_table._cells.items():
            cell.set_edgecolor('w')
            if k[0] == 0 or k[1] < 0:
                cell.set_text_props(weight='bold', color='w')
                max_len = 8
                if k[0] == 0 and len(cell.get_text().get_text()) > max_len:
                    # header only
                    cell.get_text().set_text(cell.get_text().get_text()[:max_len])
                    # cell.set_fontsize(5)
                cell.set_facecolor('#40466e')
            else:
                cell.set_facecolor(['w', '#f1f1f2'][k[0] % 2])
        f.tight_layout()
        pdf.savefig(f)

    # charts for each of the claims vs ordinary shares
    breaks = get_breaks(CAP, return_as_series=False)
    points = np.linspace(0, breaks.max() * 1.2, 5000)
    weights = get_weights(CAP, breaks, return_as_df=False)  # shape (CAP.index, breaks+1)
    fv = get_fv(breaks, points)  # shape (breaks+1, len(V))
    val = pd.DataFrame(np.matmul(weights, fv), index=CAP.index)

    s = val.loc['Ordinary shares'] / CAP.loc['Ordinary shares', 'Q']
    for claim in CAP.index:
        if claim=='Ordinary shares':
            continue

        f, ax = plt.subplots(figsize=(10, 6))
        claim_per_unit = val.loc[claim]  / CAP.loc[claim, 'Q']
        _ = ax.plot(s, claim_per_unit, 'o', label=CAP.loc[claim, 'Conversion price'])
        _ = ax.set_xlabel('Ordinary shares')
        _ = ax.set_ylabel(claim)
        _ = ax.grid(True, which='both', linewidth=2)
        _ = ax.legend()
        _ = plt.title(f'{claim} per unit vs Ordinary shares')
        pdf.savefig(f)

        mask = (s >= CAP.loc[claim, 'Conversion price'] * 0.85) & (s <= CAP.loc[claim, 'Conversion price'] * 1.15)
        f, ax = plt.subplots(figsize=(10, 6))
        _ = ax.plot(s[mask], claim_per_unit[mask], 'o', label=CAP.loc[claim, 'Conversion price'])
        _ = ax.set_xlabel('Ordinary shares')
        _ = ax.set_ylabel(claim)
        _ = ax.grid(True, which='both', linewidth=2)
        _ = ax.legend()
        _ = plt.title(f'{claim} per unit vs Ordinary shares - zoom in ')
        pdf.savefig(f)

        f, ax = plt.subplots(figsize=(10, 6))
        _ = ax.plot(points / 1e6, claim_per_unit, '.', label=claim)
        _ = ax.plot(points / 1e6, s, '.', label='Ordinary shares')
        _ = ax.set_xlabel('V (millions)')
        _ = ax.set_ylabel('PPS')
        _ = ax.grid(True, which='both', linewidth=2)
        _ = ax.legend()
        _ = plt.title(f'{claim} per unit vs V (millions)')
        pdf.savefig(f)

        f, ax = plt.subplots(figsize=(10, 6))
        _ = ax.plot(points[mask] / 1e6, claim_per_unit[mask], '.', label=claim)
        _ = ax.plot(points[mask] / 1e6, s[mask], '.', label='Ordinary shares')
        _ = ax.set_xlabel('V (millions)')
        _ = ax.set_ylabel('PPS')
        _ = ax.grid(True, which='both', linewidth=2)
        _ = ax.legend()
        _ = plt.title(f'{claim} per unit vs V (millions) - zoom in')
        pdf.savefig(f)

    pdf.close()

def cap_analytic_model_validation(
    V0: float,
    CAP: pd.DataFrame,
    params: Dict[str, Any],
)-> Tuple:
    """
    runs validation by visualization

    Args:
        V0 (float): value of the firm on the valuation date
        CAP (pd.DataFrame): CAP structure of the firm
        params (Dict[str, Any]): the valuation parameters:
            t (float):      model time
            rf (float):     risk free rate
            sigma (float):  volatility
            div (float):    dividend yield

    Returns:
        Tuple: _description_
    """
    # create a terminal value of the firm vector:
    z = np.arange(-3, 3.00005, 0.00005)
    VT = V0 * np.exp((params["rf"]-params["div"]-0.5*params["sigma"]**2)*params["t"]+
                        params["sigma"]*(params["t"]**0.5)*z)

    breaks = get_breaks(CAP)
    weights = get_weights(CAP, breaks)
    fv_segments = get_fv(breaks, VT)
    fv_claims = np.matmul(weights, fv_segments)

    print("Total view")
    s = fv_claims.loc['Ordinary shares'] / CAP.loc['Ordinary shares', 'Q']
    for claim in CAP.index:
        if claim=='Ordinary shares':
            continue
        mask = s>=0
        f, ax = plt.subplots(figsize=(10, 6))
        _ = ax.plot(s[mask], fv_claims.loc[claim][mask],'o',label =CAP.loc[claim, 'Conversion price'])
        _= ax.legend()
        _= plt.title(claim)
        _= plt.show()

    print("near conversion view")
    for claim in CAP.index:
        if claim=='Ordinary shares':
            continue
        mask = (s >= CAP.loc[claim, 'Conversion price'] - 0.25) & (s <= CAP.loc[claim, 'Conversion price'] + 0.25)
        f, ax = plt.subplots(figsize=(10, 6))
        _ = ax.plot(s[mask], fv_claims.loc[claim][mask],'o',label =CAP.loc[claim, 'Conversion price'])
        _=ax.legend()
        _=plt.title(claim)

    return fv_claims