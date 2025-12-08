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
                if 'ldr' in log:
                    ldr_readings.append(log['ldr'])
                if 'air' in log:
                    air_readings.append(log['air'])
                if 'crowd' in log:
                    crowd_readings.append(log['crowd'])
                    
        # Calculate statistics
        def calc_stats(readings: List[int]) -> Dict:
            if not readings:
                return {'min': 0, 'max': 0, 'avg': 0, 'count': 0}
            return {
                'min': min(readings),
                'max': max(readings),
                'avg': round(sum(readings) / len(readings), 2),
                'count': len(readings)
            }
        
        return {
            'total_logs': len(weekly_logs),
            'date_range': {
                'start': week_ago.isoformat(),
                'end': datetime.now().isoformat()
            },
            'event_summary': event_counts,
            'lighting': {
                'transitions_on': light_transitions['on'],
                'transitions_off': light_transitions['off'],
                'total_transitions': sum(light_transitions.values())
            },
            'staff_notifications': staff_notifications,
            'sensor_statistics': {
                'ldr': calc_stats(ldr_readings),
                'air_quality': calc_stats(air_readings),
                'crowd_level': calc_stats(crowd_readings)
            }
        }

    #analyse city council bars data 
    def analyze_city_council_data(self) -> Dict[str, Any]:
        data = self.load_json_file(self.cc_bars_path)
        bars = data.get('bars', []) if isinstance(data, dict) else []
        
        status_counts = {'alert': 0, 'warning': 0, 'normal': 0}
        light_levels = []
        distances = []
        bar_details = []
        
        for bar in bars:
            status = bar.get('status', 'normal')
            status_counts[status] = status_counts.get(status, 0) + 1
            
            if 'light_level' in bar:
                light_levels.append(bar['light_level'])
            if 'distance' in bar:
                distances.append(bar['distance'])
            
            bar_details.append({
                'name': bar.get('name', 'Unknown'),
                'address': bar.get('address', 'N/A'),
                'status': status,
                'light_level': bar.get('light_level', 0),
                'distance': bar.get('distance', 0.0)
            })
        
        # Calculate averages
        avg_light = round(sum(light_levels) / len(light_levels), 2) if light_levels else 0
        avg_distance = round(sum(distances) / len(distances), 2) if distances else 0
        
        return {
            'total_bars': len(bars),
            'status_distribution': status_counts,
            'average_light_level': avg_light,
            'average_distance': avg_distance,
            'bars': bar_details,
            'compliance_rate': round((status_counts.get('normal', 0) / len(bars) * 100), 2) if bars else 0
        }
    

    #analyse crowdiness map data
    def analyze_crowdedness_data(self) -> Dict[str, Any]:

        data = self.load_json_file(self.map_data_path)
        bars = data.get('bars', []) if isinstance(data, dict) else []
        
        total_capacity = sum(bar.get('capacity', 0) for bar in bars)
        
        return {
            'total_venues': len(bars),
            'total_capacity': total_capacity,
            'average_capacity': round(total_capacity / len(bars), 2) if bars else 0,
            'venues': [
                {
                    'id': bar.get('id'),
                    'name': bar.get('name'),
                    'capacity': bar.get('capacity', 0),
                    'location': {'x': bar.get('x', 0), 'y': bar.get('y', 0)}
                }
                for bar in bars
            ]
        }
    
    #analyse bar data for customers
    def analyze_customer_data(self) -> Dict[str, Any]:
            
            data = self.load_json_file(self.test_bars_path)
            bars = data.get('bars', []) if isinstance(data, dict) else []
            
            status_summary = {}
            air_quality_stats = []
            
            for bar in bars:
                status = bar.get('status', 'Unknown')
                status_summary[status] = status_summary.get(status, 0) + 1
                
                # Extract AQI from air quality string
                air_quality = bar.get('air_quality', '')
                try:
                    if 'AQI' in air_quality:
                        aqi = int(air_quality.split('(')[1].split(' ')[0])
                        air_quality_stats.append(aqi)
                except:
                    pass
            
            avg_aqi = round(sum(air_quality_stats) / len(air_quality_stats), 2) if air_quality_stats else 0
            
            return {
                'total_bars': len(bars),
                'status_distribution': status_summary,
                'average_aqi': avg_aqi,
                'air_quality_range': {
                    'min': min(air_quality_stats) if air_quality_stats else 0,
                    'max': max(air_quality_stats) if air_quality_stats else 0
                }
            }

    #generate insights from the data
    def generate_insights(self, report_data: Dict) -> List[str]:
       
        insights = []
        
        # Sensor insights
        sensor_stats = report_data.get('sensor_analysis', {}).get('sensor_statistics', {})
        air = sensor_stats.get('air_quality', {})
        if air.get('max', 0) > 100:
            insights.append(f"Air quality exceeded safe limits (max: {air['max']} AQI). Consider ventilation improvements.")
        
        crowd = sensor_stats.get('crowd_level', {})
        if crowd.get('max', 0) > 100:
            insights.append(f"High crowd levels detected (max: {crowd['max']} people). Capacity management needed.")
        
        # City Council insights
        cc_data = report_data.get('city_council_analysis', {})
        compliance = cc_data.get('compliance_rate', 0)
        if compliance < 80:
            insights.append(f"Compliance rate is {compliance}%. Increased monitoring recommended.")
        
        status = cc_data.get('status_distribution', {})
        if status.get('alert', 0) > 0:
            insights.append(f"{status['alert']} venue(s) in alert status requiring immediate attention.")
        
        # Lighting insights
        lighting = report_data.get('sensor_analysis', {}).get('lighting', {})
        if lighting.get('total_transitions', 0) > 100:
            insights.append(f"High lighting activity ({lighting['total_transitions']} transitions). System functioning normally.")
        
        # Staff notifications
        notifications = report_data.get('sensor_analysis', {}).get('staff_notifications', 0)
        if notifications > 20:
            insights.append(f"{notifications} staff notifications sent this week. Review response protocols.")
        
        if not insights:
            insights.append("All systems operating within normal parameters.")
        
        return insights
    
    #create summary
    def create_executive_summary(self, report: Dict) -> Dict[str, Any]:
        sensor = report.get('sensor_analysis', {})
        cc = report.get('city_council_analysis', {})
        crowd = report.get('crowdedness_analysis', {})
        
        return {
            'total_events_logged': sensor.get('total_logs', 0),
            'venues_monitored': cc.get('total_bars', 0),
            'alert_venues': cc.get('status_distribution', {}).get('alert', 0),
            'warning_venues': cc.get('status_distribution', {}).get('warning', 0),
            'total_capacity': crowd.get('total_capacity', 0),
            'average_air_quality': sensor.get('sensor_statistics', {}).get('air_quality', {}).get('avg', 0),
            'staff_notifications': sensor.get('staff_notifications', 0),
            'compliance_percentage': cc.get('compliance_rate', 0)
        }
    

    #generate complete weekly report
    def generate_report(self) -> Dict[str, Any]:

        print("🔄 Generating weekly report...")
        
        report = {
            'report_metadata': {
                'generated_at': datetime.now().isoformat(),
                'report_period': 'weekly',
                'version': '1.0',
                'system': 'Smart City - Street of Bars'
            },
            'sensor_analysis': self.analyze_sensor_logs(),
            'city_council_analysis': self.analyze_city_council_data(),
            'crowdedness_analysis': self.analyze_crowdedness_data(),
            'customer_analysis': self.analyze_customer_data()
        }
        
        # Add insights
        report['insights'] = self.generate_insights(report)
        
        # Add summary
        report['executive_summary'] = self.create_executive_summary(report)
        
        self.current_report = report
        self.notify_observers()
        
        return report 

    #save report to a json file
    def save_report(self, report: Dict = None, filename: str = None) -> Path:
        if report is None:
            report = self.current_report
        
        if report is None:
            raise ValueError("No report to save")
        
        if filename is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"weekly_report_{timestamp}.json"
        
        filepath = self.reports_dir / filename
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        
        print(f"Report saved to: {filepath}")
        return filepath

    def generate_and_save(self): return self.save_report(self.generate_report())


    def load_latest_report(self) -> bool:
        try:
            reports = list(self.reports_dir.glob("weekly_report_*.json"))
            if not reports:
                return False
            
            latest = max(reports, key=lambda p: p.stat().st_mtime)
            
            with open(latest, 'r', encoding='utf-8') as f:
                self.current_report = json.load(f)
            
            self.notify_observers()
            return True
        except Exception as e:
            print(f"Error loading latest report: {e}")
            return False
    
    #load a specific report file
    def load_report_from_file(self, filepath: Path) -> bool:
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                self.current_report = json.load(f)
            
            self.notify_observers()
            return True
        except Exception as e:
            print(f"Error loading report: {e}")
            return False
    

#functions for current report
    def get_current_report(self) -> Dict[str, Any]:
        return self.current_report
    
    def get_executive_summary(self) -> Dict[str, Any]:
        if self.current_report:
            return self.current_report.get('executive_summary', {})
        return {}
    
    def get_insights(self) -> List[str]:
        if self.current_report:
            return self.current_report.get('insights', [])
        return []  

    def get_sensor_analysis(self) -> Dict[str, Any]:
        if self.current_report:
            return self.current_report.get('sensor_analysis', {})
        return {}
    
    def get_city_council_analysis(self) -> Dict[str, Any]:
        if self.current_report:
            return self.current_report.get('city_council_analysis', {})
        return {}
    
    def get_crowdedness_analysis(self) -> Dict[str, Any]:
        if self.current_report:
            return self.current_report.get('crowdedness_analysis', {})
        return {}
    
    def get_customer_analysis(self) -> Dict[str, Any]:
        if self.current_report:
            return self.current_report.get('customer_analysis', {})
        return {}
    


    def get_report_metadata(self) -> Dict[str, Any]:
        if self.current_report:
            return self.current_report.get('report_metadata', {})
        return {}