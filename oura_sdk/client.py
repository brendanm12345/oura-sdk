"""
Oura Ring Python SDK
Clean wrapper around the Oura API v2 — returns pandas DataFrames.
"""

import os
from datetime import datetime, timedelta
from typing import Optional

import pandas as pd
import requests


BASE_URL = "https://api.ouraring.com/v2/usercollection"


class OuraClient:
    """
    Client for the Oura Ring API v2.

    Usage:
        client = OuraClient()                        # reads OURA_TOKEN from env
        client = OuraClient(token="my_token")        # explicit token

        df = client.get_sleep(days=30)
        df = client.get_sleep("2026-01-01", "2026-02-01")
    """

    def __init__(self, token: Optional[str] = None):
        self.token = token or os.environ.get("OURA_TOKEN")
        if not self.token:
            raise ValueError(
                "Oura token required. Pass token= or set OURA_TOKEN env var."
            )
        self.session = requests.Session()
        self.session.headers.update({"Authorization": f"Bearer {self.token}"})

    def _date_range(self, start_date, end_date, days=30):
        """Resolve date params to (start_str, end_str)."""
        if start_date is None:
            end_date = end_date or datetime.today()
            if isinstance(end_date, str):
                end_date = datetime.fromisoformat(end_date)
            start_date = end_date - timedelta(days=days)
        if isinstance(start_date, datetime):
            start_date = start_date.date()
        if isinstance(end_date, datetime):
            end_date = end_date.date()
        return str(start_date), str(end_date or datetime.today().date())

    def _get(self, endpoint: str, params: dict) -> list:
        """Fetch all pages from an endpoint."""
        url = f"{BASE_URL}/{endpoint}"
        results = []
        while url:
            resp = self.session.get(url, params=params)
            resp.raise_for_status()
            data = resp.json()
            results.extend(data.get("data", []))
            url = data.get("next_token")  # pagination
            params = {}  # next_token is passed as part of next URL
        return results

    def get_sleep(
        self,
        start_date=None,
        end_date=None,
        days: int = 30,
    ) -> pd.DataFrame:
        """
        Fetch sleep data as a DataFrame.

        Columns:
            date, bedtime_start, bedtime_end, total_sleep_hrs, deep_sleep_hrs,
            rem_sleep_hrs, light_sleep_hrs, awake_hrs, efficiency,
            latency_min, restless_periods, avg_heart_rate, avg_hrv,
            lowest_heart_rate, type
        """
        start, end = self._date_range(start_date, end_date, days)
        records = self._get("sleep", {"start_date": start, "end_date": end})

        rows = []
        for r in records:
            if r.get("type") != "long_sleep":
                continue  # skip naps
            rows.append({
                "date": pd.to_datetime(r["day"]),
                "bedtime_start": pd.to_datetime(r["bedtime_start"]),
                "bedtime_end": pd.to_datetime(r["bedtime_end"]),
                "total_sleep_hrs": round(r.get("total_sleep_duration", 0) / 3600, 2),
                "deep_sleep_hrs": round(r.get("deep_sleep_duration", 0) / 3600, 2),
                "rem_sleep_hrs": round(r.get("rem_sleep_duration", 0) / 3600, 2),
                "light_sleep_hrs": round(r.get("light_sleep_duration", 0) / 3600, 2),
                "awake_hrs": round(r.get("awake_time", 0) / 3600, 2),
                "efficiency": r.get("efficiency"),
                "latency_min": round(r.get("latency", 0) / 60, 1),
                "restless_periods": r.get("restless_periods"),
                "avg_heart_rate": r.get("average_heart_rate"),
                "avg_hrv": r.get("average_hrv"),
                "lowest_heart_rate": r.get("lowest_heart_rate"),
                "type": r.get("type"),
            })

        df = pd.DataFrame(rows)
        if not df.empty:
            df = df.sort_values("date").reset_index(drop=True)
        return df

    def get_readiness(
        self,
        start_date=None,
        end_date=None,
        days: int = 30,
    ) -> pd.DataFrame:
        """
        Fetch daily readiness scores as a DataFrame.

        Columns:
            date, score, temperature_deviation, temperature_trend_deviation,
            + all contributor columns (activity_balance, body_temperature, etc.)
        """
        start, end = self._date_range(start_date, end_date, days)
        records = self._get("daily_readiness", {"start_date": start, "end_date": end})

        rows = []
        for r in records:
            row = {
                "date": pd.to_datetime(r["day"]),
                "score": r.get("score"),
                "temperature_deviation": r.get("temperature_deviation"),
                "temperature_trend_deviation": r.get("temperature_trend_deviation"),
            }
            for k, v in (r.get("contributors") or {}).items():
                row[f"contributor_{k}"] = v
            rows.append(row)

        df = pd.DataFrame(rows)
        if not df.empty:
            df = df.sort_values("date").reset_index(drop=True)
        return df

    def get_activity(
        self,
        start_date=None,
        end_date=None,
        days: int = 30,
    ) -> pd.DataFrame:
        """
        Fetch daily activity data as a DataFrame.

        Columns:
            date, score, active_calories, total_calories, steps,
            equivalent_walking_distance_km, high_activity_min,
            medium_activity_min, low_activity_min, sedentary_min,
            resting_time_min, average_met
        """
        start, end = self._date_range(start_date, end_date, days)
        records = self._get("daily_activity", {"start_date": start, "end_date": end})

        rows = []
        for r in records:
            rows.append({
                "date": pd.to_datetime(r["day"]),
                "score": r.get("score"),
                "active_calories": r.get("active_calories"),
                "total_calories": r.get("total_calories"),
                "steps": r.get("steps"),
                "equivalent_walking_distance_km": round(
                    (r.get("equivalent_walking_distance") or 0) / 1000, 2
                ),
                "high_activity_min": round(r.get("high_activity_time", 0) / 60, 1),
                "medium_activity_min": round(r.get("medium_activity_time", 0) / 60, 1),
                "low_activity_min": round(r.get("low_activity_time", 0) / 60, 1),
                "sedentary_min": round(r.get("sedentary_time", 0) / 60, 1),
                "resting_time_min": round(r.get("resting_time", 0) / 60, 1),
                "average_met": r.get("average_met_minutes"),
            })

        df = pd.DataFrame(rows)
        if not df.empty:
            df = df.sort_values("date").reset_index(drop=True)
        return df

    def get_hrv(
        self,
        start_date=None,
        end_date=None,
        days: int = 30,
    ) -> pd.DataFrame:
        """
        Fetch daily HRV summary as a DataFrame.
        HRV data is derived from sleep records (no standalone endpoint).

        Columns:
            date, avg_hrv, min_hrv, max_hrv
        """
        start, end = self._date_range(start_date, end_date, days)
        records = self._get("sleep", {"start_date": start, "end_date": end})

        rows = []
        for r in records:
            if r.get("type") != "long_sleep":
                continue
            hrv_items = [x for x in (r.get("hrv", {}).get("items") or []) if x is not None]
            rows.append({
                "date": pd.to_datetime(r["day"]),
                "avg_hrv": r.get("average_hrv"),
                "min_hrv": min(hrv_items) if hrv_items else None,
                "max_hrv": max(hrv_items) if hrv_items else None,
            })

        df = pd.DataFrame(rows)
        if not df.empty:
            df = df.sort_values("date").reset_index(drop=True)
        return df

    def get_stress(
        self,
        start_date=None,
        end_date=None,
        days: int = 30,
    ) -> pd.DataFrame:
        """
        Fetch daily stress data as a DataFrame (if available on your plan).

        Columns:
            date, stress_high_min, recovery_high_min, day_summary
        """
        start, end = self._date_range(start_date, end_date, days)
        try:
            records = self._get("daily_stress", {"start_date": start, "end_date": end})
        except requests.HTTPError:
            return pd.DataFrame(columns=["date", "stress_high_min", "recovery_high_min", "day_summary"])

        rows = []
        for r in records:
            rows.append({
                "date": pd.to_datetime(r["day"]),
                "stress_high_min": round(r.get("stress_high", 0) / 60, 1),
                "recovery_high_min": round(r.get("recovery_high", 0) / 60, 1),
                "day_summary": r.get("day_summary"),
            })

        df = pd.DataFrame(rows)
        if not df.empty:
            df = df.sort_values("date").reset_index(drop=True)
        return df
