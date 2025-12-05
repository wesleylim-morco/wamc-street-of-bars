import json
import os
from datetime import datetime, timedelta
from typing import Dict, List, Any, Callable
from pathlib import Path

class WeeklyReportModel:

    def __init__(self, json_data_dir: str = "Json Data"):
        #initialise the model with data paths and observers
        self.base_dir = Path(__file__).parent
        self.reports_dir = self.base_dir / "Weekly Reports"
        self.reports_dir.mkdir(exist_ok=True)

        #data file paths
        self.sensor_log_path = self.base_dir / "sensor_log.json"
        self.cc_bars_path = self.base_dir / json_data_dir / "CC_barsData.json"
        self.map_data_path = self.base_dir / json_data_dir / "map_data.json"
        self.test_bars_path = self.base_dir / json_data_dir / "test_bars.json"

        #current report data
        self.current_report = None
        self.observers: List[Callable] = [] 
    
        #load latest report if available 
        self.load_latest_report() 


    def _json_base_dir(self): #get the json data directory path
        here = os.path.dirname(os.path.abspath(__file__)) 
        return os.path.abspath(os.path.join(here, "...", "Json Data")) 
    
    def add_observer(self, callback: Callable): #register an observer to be notified of changes.
        if callback not in self.observers: 
            self.observers.append(callback) 

    def notify_observers(self):#notify all observers of data change
        for callback in self.observers:
            callback()
    
    def load_json_file(self, filepath: Path) -> Dict | List: #safely load a json file
        try:
            if filepath.exists():
                with open(filepath, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            print(f"Error loading {filepath}: {e}")
        return {} if filepath.suffix == '.json' else []

    def _stats(self, r): return {'min': min(r), 'max': max(r), 'avg': round(sum(r)/len(r), 2), 'count': len(r)} if r else {'min': 0, 'max': 0, 'avg': 0, 'count': 0}
    
    def get_available_reports(self): return sorted(self.reports_dir.glob("weekly_report_*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    def load_report(self, fp): self.current_report = self._load_json(fp); self.notify(); return self.current_report
    def get_current_report(self): return self.current_report
    
    def analyze_sensor_logs(self): #analyse sensor log data for the week 
        logs = self._load_json(self.sensor_log_path)
        if not isinstance(logs, list): 
            logs = [] 

        #filter lofs from the past week
        week_ago = datetime.now() - timedelta(days=7)
        weekly_logs = []

        for log in logs: 
            try: 
                log_time = datetime.fromisoformat(log.get('timestamp', '')) 
                if log_time >= week_ago: 
                    weekly_logs.append(log)
            except: 
                continue

        #analyse events 
        event_counts = {} 
        light_transitions = {'on': 0, 'off': 0} 
        staff_notifications = 0

        #sensor readings
        ldr_readings = [] 
        air_readings = [] 
        crowd_readings = []

        for log in weekly_logs:
            event = log.get('event', '')
            event_counts[event] = event_counts.get(event, 0) + 1

            if event == 'lights_on': 
                light_on += 1
            elif event == 'lights_off': 
                light_off += 1
            elif event == 'notify_staff': 
                staff_notify += 1
            elif event == 'apply': 
                ldr += [log['ldr']] if 'ldr' in log else []; air += [log['air']] if 'air' in log else []; crowd += [log['crowd']] if 'crowd' in log else []
        return {'total_logs': len(weekly_logs), 'date_range': {'start': week_ago.isoformat(), 'end': datetime.now().isoformat()}, 'event_summary': events, 'lighting': {'transitions_on': light_on, 'transitions_off': light_off, 'total_transitions': light_on + light_off}, 'staff_notifications': staff_notify, 'sensor_statistics': {'ldr': self._stats(ldr), 'air_quality': self._stats(air), 'crowd_level': self._stats(crowd)}}
    
    def analyze_city_council_data(self):
        bars = self._load_json(self.cc_bars_path).get('bars', []) if isinstance(self._load_json(self.cc_bars_path), dict) else []
        status_counts, lights, distances = {'alert': 0, 'warning': 0, 'normal': 0}, [], []
        for b in bars: status_counts[b.get('status', 'normal')] += 1; lights += [b['light_level']] if 'light_level' in b else []; distances += [b['distance']] if 'distance' in b else []
        avg_light = round(sum(lights)/len(lights), 2) if lights else 0
        avg_dist = round(sum(distances)/len(distances), 2) if distances else 0
        return {'total_bars': len(bars), 'status_distribution': status_counts, 'average_light_level': avg_light, 'average_distance': avg_dist, 'bars': [{'name': b.get('name', 'Unknown'), 'address': b.get('address', 'N/A'), 'status': b.get('status', 'normal'), 'light_level': b.get('light_level', 0), 'distance': b.get('distance', 0)} for b in bars], 'compliance_rate': round(status_counts.get('normal', 0) / len(bars) * 100, 2) if bars else 0}
    
    def analyze_crowdedness_data(self):
        bars = self._load_json(self.map_data_path).get('bars', []) if isinstance(self._load_json(self.map_data_path), dict) else []
        total_cap = sum(b.get('capacity', 0) for b in bars)
        return {'total_venues': len(bars), 'total_capacity': total_cap, 'average_capacity': round(total_cap/len(bars), 2) if bars else 0, 'venues': [{'id': b.get('id'), 'name': b.get('name'), 'capacity': b.get('capacity', 0), 'location': {'x': b.get('x', 0), 'y': b.get('y', 0)}} for b in bars]}
    
    def analyze_customer_data(self):
        bars = self._load_json(self.test_bars_path).get('bars', []) if isinstance(self._load_json(self.test_bars_path), dict) else []
        status_dict, aqi_stats = {}, []
        for b in bars: status_dict[b.get('status', 'Unknown')] = status_dict.get(b.get('status', 'Unknown'), 0) + 1; aqi_stats += [int(b.get('air_quality', '').split('(')[1].split(' ')[0])] if 'AQI' in b.get('air_quality', '') else []
        avg_aqi = round(sum(aqi_stats)/len(aqi_stats), 2) if aqi_stats else 0
        return {'total_bars': len(bars), 'status_distribution': status_dict, 'average_aqi': avg_aqi, 'air_quality_range': {'min': min(aqi_stats) if aqi_stats else 0, 'max': max(aqi_stats) if aqi_stats else 0}}
    
    def generate_insights(self, report):
        insights = []
        air = report.get('sensor_analysis', {}).get('sensor_statistics', {}).get('air_quality', {})
        if air.get('max', 0) > 100: insights.append(f"⚠️ Air quality exceeded safe limits (max: {air['max']} AQI).")
        crowd = report.get('sensor_analysis', {}).get('sensor_statistics', {}).get('crowd_level', {})
        if crowd.get('max', 0) > 100: insights.append(f"👥 High crowd levels (max: {crowd['max']}).")
        cc = report.get('city_council_analysis', {})
        if cc.get('compliance_rate', 0) < 80: insights.append(f"📊 Compliance: {cc.get('compliance_rate', 0)}%")
        if cc.get('status_distribution', {}).get('alert', 0) > 0: insights.append(f"🚨 {cc['status_distribution']['alert']} venues in alert status.")
        return insights if insights else ["✅ All systems normal."]
    
    def generate_report(self):
        report = {'report_metadata': {'generated_at': datetime.now().isoformat(), 'report_period': 'weekly', 'version': '1.0', 'system': 'Smart City - Street of Bars'}, 'sensor_analysis': self.analyze_sensor_logs(), 'city_council_analysis': self.analyze_city_council_data(), 'crowdedness_analysis': self.analyze_crowdedness_data(), 'customer_analysis': self.analyze_customer_data()}
        report['insights'] = self.generate_insights(report)
        sensor, cc, crowd = report['sensor_analysis'], report['city_council_analysis'], report['crowdedness_analysis']
        report['executive_summary'] = {'total_events_logged': sensor.get('total_logs', 0), 'venues_monitored': cc.get('total_bars', 0), 'alert_venues': cc.get('status_distribution', {}).get('alert', 0), 'warning_venues': cc.get('status_distribution', {}).get('warning', 0), 'total_capacity': crowd.get('total_capacity', 0), 'average_air_quality': sensor.get('sensor_statistics', {}).get('air_quality', {}).get('avg', 0), 'staff_notifications': sensor.get('staff_notifications', 0), 'compliance_percentage': cc.get('compliance_rate', 0)}
        self.current_report = report
        self.notify()
        return report
    
    def save_report(self, report=None, filename=None):
        report = report or self.current_report
        filename = filename or f"weekly_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        fp = self.reports_dir / filename
        json.dump(report, open(fp, 'w', encoding='utf-8'), indent=2)
        print(f"✅ Report saved: {fp}")
        return fp
    
    def generate_and_save(self): return self.save_report(self.generate_report())
