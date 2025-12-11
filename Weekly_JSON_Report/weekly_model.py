import json
import os
from datetime import datetime, timedelta
from typing import Dict, List, Any, Callable
from pathlib import Path
import statistics


class WeeklyReportModel:
    """Enhanced model for generating comprehensive weekly reports"""
    
    def __init__(self):
        self.base_dir = Path(__file__).parent.parent
        self.reports_dir = self.base_dir / "Weekly Reports"
        self.reports_dir.mkdir(exist_ok=True)
        
        # Data file paths
        self.json_data_dir = self.base_dir / "Json Data"
        self.sensor_log_path = self.base_dir / "sensor_log.json"
        self.cc_bars_path = self.json_data_dir / "CC_barsData.json"
        self.map_data_path = self.json_data_dir / "map_data.json"
        self.test_bars_path = self.json_data_dir / "test_bars.json"
        self.police_path = self.base_dir / "police.json"
        
        self.current_report = None
        self.observers: List[Callable] = []
        
        # Try to load latest report
        self.load_latest_report()
    
    def attach(self, callback: Callable):
        """Register observer"""
        if callback not in self.observers:
            self.observers.append(callback)
    
    def notify(self):
        """Notify all observers"""
        for callback in self.observers:
            callback()
    
    def _load_json(self, filepath: Path) -> Dict | List:
        """Safely load JSON file"""
        try:
            if filepath.exists():
                with open(filepath, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            print(f"Error loading {filepath}: {e}")
        return {}
    
    def _safe_stats(self, values: List[float]) -> Dict[str, float]:
        """Calculate statistics safely"""
        if not values:
            return {'min': 0, 'max': 0, 'avg': 0, 'median': 0, 'count': 0}
        return {
            'min': round(min(values), 2),
            'max': round(max(values), 2),
            'avg': round(statistics.mean(values), 2),
            'median': round(statistics.median(values), 2),
            'count': len(values)
        }
    
    def analyze_sensor_logs(self) -> Dict[str, Any]:
        """Analyze sensor log data for the week"""
        logs = self._load_json(self.sensor_log_path)
        if not isinstance(logs, list):
            logs = []
        
        # Filter logs from past week
        week_ago = datetime.now() - timedelta(days=7)
        weekly_logs = []
        
        for log in logs:
            try:
                log_time = datetime.fromisoformat(log.get('timestamp', ''))
                if log_time >= week_ago:
                    weekly_logs.append(log)
            except:
                continue
        
        # Event counting
        event_counts = {}
        lights_on = 0
        lights_off = 0
        staff_notifications = 0
        
        # Sensor readings
        ldr_readings = []
        air_readings = []
        crowd_readings = []
        dusk_thresholds = []
        
        for log in weekly_logs:
            event = log.get('event', '')
            event_counts[event] = event_counts.get(event, 0) + 1
            
            if event == 'lights_on':
                lights_on += 1
            elif event == 'lights_off':
                lights_off += 1
            elif event == 'notify_staff':
                staff_notifications += 1
            elif event == 'apply':
                if 'ldr' in log:
                    ldr_readings.append(log['ldr'])
                if 'air' in log:
                    air_readings.append(log['air'])
                if 'crowd' in log:
                    crowd_readings.append(log['crowd'])
                if 'dusk_threshold' in log:
                    dusk_thresholds.append(log['dusk_threshold'])
        
        return {
            'total_logs': len(weekly_logs),
            'date_range': {
                'start': week_ago.strftime('%Y-%m-%d'),
                'end': datetime.now().strftime('%Y-%m-%d')
            },
            'event_summary': event_counts,
            'lighting': {
                'transitions_on': lights_on,
                'transitions_off': lights_off,
                'total_transitions': lights_on + lights_off
            },
            'staff_notifications': staff_notifications,
            'sensor_statistics': {
                'ldr': self._safe_stats(ldr_readings),
                'air_quality': self._safe_stats(air_readings),
                'crowd_level': self._safe_stats(crowd_readings),
                'dusk_threshold': self._safe_stats(dusk_thresholds)
            },
            'air_quality_violations': len([a for a in air_readings if a > 100]),
            'high_crowd_events': len([c for c in crowd_readings if c > 100])
        }
    
    def analyze_city_council_data(self) -> Dict[str, Any]:
        """Analyze City Council bars data"""
        data = self._load_json(self.cc_bars_path)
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
        
        return {
            'total_bars': len(bars),
            'status_distribution': status_counts,
            'light_level_stats': self._safe_stats(light_levels),
            'distance_stats': self._safe_stats(distances),
            'bars': bar_details,
            'compliance_rate': round((status_counts.get('normal', 0) / len(bars) * 100), 2) if bars else 0,
            'alert_venues': [b['name'] for b in bar_details if b['status'] == 'alert'],
            'warning_venues': [b['name'] for b in bar_details if b['status'] == 'warning']
        }
    
    def analyze_crowdedness_data(self) -> Dict[str, Any]:
        """Analyze crowdedness map data"""
        data = self._load_json(self.map_data_path)
        bars = data.get('bars', []) if isinstance(data, dict) else []
        
        capacities = [bar.get('capacity', 0) for bar in bars]
        total_capacity = sum(capacities)
        
        return {
            'total_venues': len(bars),
            'total_capacity': total_capacity,
            'capacity_stats': self._safe_stats(capacities),
            'venues': [
                {
                    'id': bar.get('id'),
                    'name': bar.get('name'),
                    'capacity': bar.get('capacity', 0),
                    'location': {'x': bar.get('x', 0), 'y': bar.get('y', 0)}
                }
                for bar in bars
            ],
            'largest_venue': max(bars, key=lambda b: b.get('capacity', 0))['name'] if bars else 'N/A',
            'smallest_venue': min(bars, key=lambda b: b.get('capacity', 0))['name'] if bars else 'N/A'
        }
    
    def analyze_customer_data(self) -> Dict[str, Any]:
        """Analyze customer bar data"""
        data = self._load_json(self.test_bars_path)
        bars = data.get('bars', []) if isinstance(data, dict) else []
        
        status_summary = {}
        air_quality_values = []
        
        for bar in bars:
            status = bar.get('status', 'Unknown')
            status_summary[status] = status_summary.get(status, 0) + 1
            
            # Extract AQI
            air_quality = bar.get('air_quality', '')
            try:
                if 'AQI' in air_quality or '(' in air_quality:
                    import re
                    match = re.search(r'(\d+)', air_quality)
                    if match:
                        air_quality_values.append(int(match.group(1)))
            except:
                pass
        
        return {
            'total_bars': len(bars),
            'status_distribution': status_summary,
            'air_quality_stats': self._safe_stats(air_quality_values),
            'good_air_quality_count': len([a for a in air_quality_values if a < 50]),
            'moderate_air_quality_count': len([a for a in air_quality_values if 50 <= a < 100]),
            'poor_air_quality_count': len([a for a in air_quality_values if a >= 100])
        }
    
    def analyze_police_data(self) -> Dict[str, Any]:
        """Analyze police surveillance data"""
        data = self._load_json(self.police_path)
        
        cameras = data.get('cameras', [])
        alerts = data.get('alerts', [])
        
        active_cameras = len([c for c in cameras if c.get('is_active')])
        cameras_with_alerts = len([c for c in cameras if c.get('has_alert')])
        
        alert_types = {}
        for alert in alerts:
            alert_type = alert.get('type', 'unknown')
            alert_types[alert_type] = alert_types.get(alert_type, 0) + 1
        
        # Count alerts by location
        location_alerts = {}
        for alert in alerts:
            cam_id = alert.get('camera_id')
            camera = next((c for c in cameras if c.get('id') == cam_id), None)
            if camera:
                loc = camera.get('location', 'Unknown')
                location_alerts[loc] = location_alerts.get(loc, 0) + 1
        
        return {
            'total_cameras': len(cameras),
            'active_cameras': active_cameras,
            'inactive_cameras': len(cameras) - active_cameras,
            'cameras_with_alerts': cameras_with_alerts,
            'total_alerts': len(alerts),
            'alert_types': alert_types,
            'alerts_by_location': location_alerts,
            'most_alerts_location': max(location_alerts.items(), key=lambda x: x[1])[0] if location_alerts else 'N/A',
            'camera_utilization_rate': round((active_cameras / len(cameras) * 100), 2) if cameras else 0
        }
    
    def generate_insights(self, report_data: Dict) -> List[str]:
        """Generate actionable insights"""
        insights = []
        
        # Sensor insights
        sensor = report_data.get('sensor_analysis', {})
        air_violations = sensor.get('air_quality_violations', 0)
        if air_violations > 0:
            insights.append(f"⚠️ {air_violations} air quality violations detected. Immediate ventilation review recommended.")
        
        high_crowd = sensor.get('high_crowd_events', 0)
        if high_crowd > 10:
            insights.append(f"👥 {high_crowd} high crowd events recorded. Consider capacity management strategies.")
        
        staff_notif = sensor.get('staff_notifications', 0)
        if staff_notif > 15:
            insights.append(f"📢 {staff_notif} staff notifications sent. Review response protocols and training.")
        
        # City Council insights
        cc = report_data.get('city_council_analysis', {})
        compliance = cc.get('compliance_rate', 0)
        if compliance < 70:
            insights.append(f"🚨 Low compliance rate ({compliance}%). Increased enforcement needed.")
        elif compliance > 90:
            insights.append(f"✅ Excellent compliance rate ({compliance}%). Current protocols effective.")
        
        alert_venues = cc.get('alert_venues', [])
        if alert_venues:
            insights.append(f"🔴 Alert status venues: {', '.join(alert_venues)}. Immediate attention required.")
        
        # Police insights
        police = report_data.get('police_analysis', {})
        total_alerts = police.get('total_alerts', 0)
        if total_alerts > 5:
            insights.append(f"🚔 {total_alerts} security alerts recorded. Enhanced surveillance recommended.")
        
        most_alert_loc = police.get('most_alerts_location', 'N/A')
        if most_alert_loc != 'N/A':
            insights.append(f"📍 Highest alert location: {most_alert_loc}. Focus monitoring resources here.")
        
        # Crowdedness insights
        crowd = report_data.get('crowdedness_analysis', {})
        total_capacity = crowd.get('total_capacity', 0)
        if total_capacity > 1000:
            insights.append(f"🏢 Total district capacity: {total_capacity} people. Adequate for high-traffic events.")
        
        if not insights:
            insights.append("✅ All systems operating within normal parameters. No action required.")
        
        return insights
    
    def create_executive_summary(self, report: Dict) -> Dict[str, Any]:
        """Create executive summary"""
        sensor = report.get('sensor_analysis', {})
        cc = report.get('city_council_analysis', {})
        crowd = report.get('crowdedness_analysis', {})
        customer = report.get('customer_analysis', {})
        police = report.get('police_analysis', {})
        
        return {
            'reporting_period': f"{sensor.get('date_range', {}).get('start')} to {sensor.get('date_range', {}).get('end')}",
            'total_events_logged': sensor.get('total_logs', 0),
            'venues_monitored': cc.get('total_bars', 0),
            'alert_venues': cc.get('status_distribution', {}).get('alert', 0),
            'warning_venues': cc.get('status_distribution', {}).get('warning', 0),
            'compliance_rate': cc.get('compliance_rate', 0),
            'total_district_capacity': crowd.get('total_capacity', 0),
            'average_air_quality': sensor.get('sensor_statistics', {}).get('air_quality', {}).get('avg', 0),
            'air_quality_violations': sensor.get('air_quality_violations', 0),
            'staff_notifications': sensor.get('staff_notifications', 0),
            'lighting_transitions': sensor.get('lighting', {}).get('total_transitions', 0),
            'security_alerts': police.get('total_alerts', 0),
            'active_cameras': police.get('active_cameras', 0),
            'camera_utilization': police.get('camera_utilization_rate', 0)
        }
    
    def generate_report(self) -> Dict[str, Any]:
        """Generate complete weekly report"""
        print("📊 Generating comprehensive weekly report...")
        
        report = {
            'report_metadata': {
                'generated_at': datetime.now().isoformat(),
                'report_period': 'weekly',
                'version': '2.0',
                'system': 'Smart City - Street of Bars Monitoring System',
                'generated_by': 'City Council Dashboard'
            },
            'sensor_analysis': self.analyze_sensor_logs(),
            'city_council_analysis': self.analyze_city_council_data(),
            'crowdedness_analysis': self.analyze_crowdedness_data(),
            'customer_analysis': self.analyze_customer_data(),
            'police_analysis': self.analyze_police_data()
        }
        
        # Add insights and summary
        report['insights'] = self.generate_insights(report)
        report['executive_summary'] = self.create_executive_summary(report)
        
        self.current_report = report
        self.notify()
        
        return report
    
    def save_report(self, report: Dict = None) -> Path:
        """Save report to JSON file"""
        if report is None:
            report = self.current_report
        
        if report is None:
            raise ValueError("No report to save")
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"weekly_report_{timestamp}.json"
        filepath = self.reports_dir / filename
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        
        print(f"✅ Report saved: {filepath}")
        return filepath
    
    def generate_and_save(self) -> Path:
        """Generate and save report"""
        report = self.generate_report()
        return self.save_report(report)
    
    def load_latest_report(self) -> bool:
        """Load most recent report"""
        try:
            reports = list(self.reports_dir.glob("weekly_report_*.json"))
            if not reports:
                return False
            
            latest = max(reports, key=lambda p: p.stat().st_mtime)
            
            with open(latest, 'r', encoding='utf-8') as f:
                self.current_report = json.load(f)
            
            self.notify()
            print(f"📂 Loaded report: {latest.name}")
            return True
        except Exception as e:
            print(f"Error loading latest report: {e}")
            return False
    
    def load_report(self, filepath: Path) -> Dict:
        """Load specific report file"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                self.current_report = json.load(f)
            self.notify()
            return self.current_report
        except Exception as e:
            raise Exception(f"Failed to load report: {e}")
    
    def get_current_report(self) -> Dict[str, Any]:
        """Get current report data"""
        return self.current_report
    
    def get_available_reports(self) -> List[Path]:
        """Get list of available reports"""
        return sorted(
            self.reports_dir.glob("weekly_report_*.json"),
            key=lambda p: p.stat().st_mtime,
            reverse=True
        )