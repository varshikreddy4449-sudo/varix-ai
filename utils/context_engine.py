"""
VARIX Personal Context Engine
Tracks: Sleep, Activity, Work/Study, Stress, Time Patterns
Provides: Context-aware responses based on user's life state
Uses SQLite for persistent storage with decay logic
"""

from datetime import datetime, timedelta
from typing import Dict, Optional, List
from utils.memory_gateways import (
    store_context_signal, fetch_context_signals,
    get_recent_sleep, get_recent_activity,
    fetch_events_by_date
)

class PersonalContextEngine:
    """
    Maintains continuous understanding of user's life context
    Influences responses naturally without explicit mention
    Uses decay logic: recent context matters more than old context
    """
    
    def __init__(self):
        """Initialize context engine (uses SQLite via memory gateways)"""
        pass  # No initialization needed, uses global memory_db
    
    def record_sleep(self, hours: float, date: Optional[str] = None):
        """Record sleep duration"""
        if not date:
            date = datetime.now().strftime("%Y-%m-%d")
        
        store_context_signal("sleep", value=hours, signal_date=date)
    
    def record_activity(
        self,
        activity_type: str,
        duration: Optional[float] = None,
        intensity: str = "moderate"
    ):
        """Record physical activity"""
        metadata = {
            "type": activity_type,
            "duration": duration,
            "intensity": intensity
        }
        
        store_context_signal(
            "activity",
            text_value=activity_type,
            value=duration,
            metadata=metadata
        )
    
    def record_work_study(self, focus_area: str, duration: Optional[float] = None):
        """Record work/study session"""
        metadata = {
            "focus": focus_area,
            "duration": duration
        }
        
        store_context_signal(
            "work_study",
            text_value=focus_area,
            value=duration,
            metadata=metadata
        )
    
    def detect_stress(self, text: str) -> bool:
        """Detect stress indicators in user text"""
        stress_keywords = [
            "stressed", "overwhelmed", "tired", "exhausted", "anxious",
            "worried", "pressure", "deadline", "too much", "can't handle",
            "burned out", "drained", "frazzled"
        ]
        
        text_lower = text.lower()
        for keyword in stress_keywords:
            if keyword in text_lower:
                store_context_signal(
                    "stress",
                    text_value=text,
                    metadata={"keyword": keyword}
                )
                return True
        return False
    
    def _apply_decay(self, signals: List[Dict], max_age_days: int = 30) -> List[Dict]:
        """
        Apply decay logic to signals (older signals have less weight)
        
        Args:
            signals: List of signal dictionaries
            max_age_days: Maximum age in days (signals older are ignored)
            
        Returns:
            Filtered and weighted signals
        """
        today = datetime.now().date()
        decayed_signals = []
        
        for signal in signals:
            try:
                signal_date = datetime.strptime(signal["signal_date"], "%Y-%m-%d").date()
                age_days = (today - signal_date).days
                
                # Filter out very old signals
                if age_days > max_age_days:
                    continue
                
                # Calculate decay weight (1.0 for today, decreasing over time)
                # Exponential decay: weight = e^(-age/decay_constant)
                decay_constant = 7.0  # Signals lose ~50% weight after 7 days
                weight = 1.0 / (1.0 + (age_days / decay_constant))
                
                signal["weight"] = weight
                signal["age_days"] = age_days
                decayed_signals.append(signal)
                
            except Exception:
                continue
        
        return decayed_signals
    
    def get_recent_sleep(self, days: int = 7) -> Optional[float]:
        """
        Get weighted average sleep over recent days (with decay)
        
        Args:
            days: Number of days to look back
            
        Returns:
            Weighted average sleep hours or None
        """
        start_date = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
        signals = fetch_context_signals("sleep", start_date=start_date)
        
        if not signals:
            return None
        
        # Apply decay
        decayed = self._apply_decay(signals, max_age_days=days)
        
        if not decayed:
            return None
        
        # Weighted average
        total_weighted = sum(s["value"] * s["weight"] for s in decayed if s.get("value"))
        total_weight = sum(s["weight"] for s in decayed if s.get("value"))
        
        if total_weight == 0:
            return None
        
        return total_weighted / total_weight
    
    def get_recent_activity(self, days: int = 2) -> List[Dict]:
        """
        Get recent physical activities (with decay weighting)
        
        Args:
            days: Number of days to look back
            
        Returns:
            List of activity signals with weights
        """
        start_date = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
        signals = fetch_context_signals("activity", start_date=start_date)
        
        # Apply decay
        return self._apply_decay(signals, max_age_days=days)
    
    def get_recent_stress(self, days: int = 7) -> List[Dict]:
        """
        Get recent stress indicators (with decay)
        
        Args:
            days: Number of days to look back
            
        Returns:
            List of stress signals with weights
        """
        start_date = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
        signals = fetch_context_signals("stress", start_date=start_date)
        
        return self._apply_decay(signals, max_age_days=days)
    
    def get_contextual_insight(self, user_text: str) -> Optional[str]:
        """
        Generate contextual insight based on user's life state
        Returns None if no relevant context, otherwise natural insight
        Uses decay logic: recent context matters more
        """
        text_lower = user_text.lower()
        
        # Check for tiredness/exhaustion
        if any(word in text_lower for word in ["tired", "exhausted", "sleepy", "can't focus", "drained"]):
            return self._generate_tiredness_insight()
        
        # Check for stress/overwhelm
        if any(word in text_lower for word in ["stressed", "overwhelmed", "pressure", "too much"]):
            return self._generate_stress_insight()
        
        # Check for low energy
        if any(word in text_lower for word in ["low energy", "sluggish", "unmotivated"]):
            return self._generate_energy_insight()
        
        return None
    
    def _generate_tiredness_insight(self) -> Optional[str]:
        """Generate insight for tiredness based on context"""
        recent_sleep = self.get_recent_sleep(3)  # Last 3 days with decay
        recent_activity = self.get_recent_activity(2)
        
        insights = []
        
        # Sleep context
        if recent_sleep:
            if recent_sleep < 5.5:
                insights.append(f"You slept about {recent_sleep:.1f} hours yesterday")
            elif recent_sleep < 6.5:
                insights.append(f"You got around {recent_sleep:.1f} hours of sleep recently")
        
        # Activity context
        if recent_activity:
            # Filter high-intensity activities
            intense = [a for a in recent_activity if a.get("metadata", {}).get("intensity") == "high"]
            if intense:
                # Use most recent intense activity
                most_recent = max(intense, key=lambda x: x.get("weight", 0))
                insights.append("trained hard")
        
        if insights:
            # Natural phrasing
            if len(insights) == 1:
                return f"{insights[0]}. Want to take it light today?"
            else:
                return f"{insights[0]} and {insights[1]}. Want to take it light today?"
        
        return None
    
    def _generate_stress_insight(self) -> Optional[str]:
        """Generate insight for stress based on context"""
        recent_stress = self.get_recent_stress(7)
        recent_sleep = self.get_recent_sleep(3)
        
        insights = []
        
        # Stress frequency
        if len(recent_stress) >= 3:
            insights.append("You've been under pressure lately")
        
        # Sleep impact
        if recent_sleep and recent_sleep < 6:
            insights.append("sleep has been shorter")
        
        if insights:
            if len(insights) == 1:
                return f"{insights[0]}. Maybe take a break?"
            else:
                return f"{insights[0]} and your {insights[1]}. Maybe take a break?"
        
        return None
    
    def _generate_energy_insight(self) -> Optional[str]:
        """Generate insight for low energy based on context"""
        recent_sleep = self.get_recent_sleep(3)
        recent_activity = self.get_recent_activity(3)
        
        insights = []
        
        if recent_sleep and recent_sleep < 6:
            insights.append("You've been sleeping less")
        
        if recent_activity:
            # Check if activity has been high
            total_weight = sum(a.get("weight", 0) for a in recent_activity)
            if total_weight > 2.0:  # High activity load
                insights.append("you've been active")
        
        if insights:
            return f"{insights[0]}. Rest might help."
        
        return None
    
    def get_time_context(self) -> Dict[str, str]:
        """Get time-of-day context for tone adaptation"""
        hour = datetime.now().hour
        
        if 5 <= hour < 12:
            return {"period": "morning", "tone": "energetic", "greeting": "Good morning"}
        elif 12 <= hour < 17:
            return {"period": "afternoon", "tone": "focused", "greeting": "Good afternoon"}
        elif 17 <= hour < 22:
            return {"period": "evening", "tone": "calm", "greeting": "Good evening"}
        else:
            return {"period": "night", "tone": "quiet", "greeting": "It's getting late"}
    
    def get_context_summary(self, days: int = 7) -> Dict:
        """
        Get comprehensive context summary for a period
        
        Args:
            days: Number of days to summarize
            
        Returns:
            Dictionary with sleep, activity, stress summaries
        """
        start_date = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
        
        sleep_avg = self.get_recent_sleep(days)
        activities = self.get_recent_activity(days)
        stress_signals = self.get_recent_stress(days)
        
        return {
            "period_days": days,
            "sleep_avg": sleep_avg,
            "activity_count": len(activities),
            "stress_count": len(stress_signals),
            "recent_activities": activities[:5],  # Top 5 by weight
            "has_low_sleep": sleep_avg is not None and sleep_avg < 6,
            "has_high_stress": len(stress_signals) >= 3
        }
    
    def get_context_snapshot(self) -> Dict:
        """
        Generate a real-time context snapshot with current state information
        Collects recent signals into a single lightweight context object
        
        Returns:
            Dictionary with context fields:
            - sleep_hours: Average sleep hours (recent, weighted)
            - last_workout_type: Type/name of last workout (e.g., "gym", "running", "yoga") or None
            - workout_intensity: Intensity of last workout ("low", "moderate", "high") or None
            - mood_keywords: List of mood/stress keywords from recent signals
            - time_of_day: Current time period ("morning", "afternoon", "evening", "night")
            - day_type: "weekday" or "weekend"
            - recent_stress_indicators: List of recent stress indicator keywords
        """
        # Get sleep hours (average from last 3 days with decay)
        sleep_hours = self.get_recent_sleep(3)
        
        # Get last workout type and intensity from events or activity signals
        last_workout_type = None
        workout_intensity = None
        
        # Try events first (timeline_events with event_type="gym" or "workout")
        start_date = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
        events = fetch_events_by_date(start_date=start_date)
        
        workout_events = [e for e in events if e.get("event_type", "").lower() in ["gym", "workout", "exercise", "training"]]
        if workout_events:
            # Get most recent workout event
            last_workout_event = max(workout_events, key=lambda x: x.get("event_date", ""))
            last_workout_type = last_workout_event.get("event_type", "").lower()
            # Try to extract more specific type from description
            description = last_workout_event.get("description", "").lower()
            if description:
                # Extract workout type from description (e.g., "legs", "chest", "cardio")
                workout_types = ["legs", "chest", "cardio", "running", "yoga", "swimming", "cycling"]
                for wtype in workout_types:
                    if wtype in description:
                        last_workout_type = wtype
                        break
        
        # If no workout events, try activity signals
        if not last_workout_type:
            activities = self.get_recent_activity(7)
            if activities:
                # Get most recent activity (assume it's a workout if not specified)
                last_activity = max(activities, key=lambda x: x.get("signal_date", ""))
                last_workout_type = last_activity.get("text_value")
                
                # Extract intensity from metadata
                metadata = last_activity.get("metadata", {})
                if isinstance(metadata, str):
                    import json
                    try:
                        metadata = json.loads(metadata)
                    except:
                        metadata = {}
                workout_intensity = metadata.get("intensity") if metadata else None
        
        # Get mood keywords from stress signals and activity metadata
        mood_keywords = []
        stress_signals = self.get_recent_stress(7)
        for signal in stress_signals:
            text_value = signal.get("text_value", "")
            metadata = signal.get("metadata", {})
            if isinstance(metadata, str):
                import json
                try:
                    metadata = json.loads(metadata)
                except:
                    metadata = {}
            
            # Extract keywords from metadata or text_value
            keyword = metadata.get("keyword", "")
            if keyword and keyword not in mood_keywords:
                mood_keywords.append(keyword)
            elif text_value:
                # Extract common mood words from text
                text_lower = text_value.lower()
                mood_keyword_list = [
                    "stressed", "overwhelmed", "tired", "exhausted", "anxious",
                    "worried", "sad", "depressed", "happy", "excited", "energetic",
                    "frustrated", "angry", "calm", "peaceful", "relaxed"
                ]
                for word in mood_keyword_list:
                    if word in text_lower and word not in mood_keywords:
                        mood_keywords.append(word)
                        break
        
        # Get recent stress indicators (separate from mood keywords)
        recent_stress_indicators = []
        for signal in stress_signals:
            metadata = signal.get("metadata", {})
            if isinstance(metadata, str):
                import json
                try:
                    metadata = json.loads(metadata)
                except:
                    metadata = {}
            
            keyword = metadata.get("keyword", "")
            if keyword and keyword not in recent_stress_indicators:
                recent_stress_indicators.append(keyword)
            else:
                text_value = signal.get("text_value", "").lower()
                stress_keywords = [
                    "stressed", "overwhelmed", "anxious", "worried", "pressure",
                    "deadline", "can't handle", "burned out", "drained", "frazzled"
                ]
                for word in stress_keywords:
                    if word in text_value and word not in recent_stress_indicators:
                        recent_stress_indicators.append(word)
                        break
        
        # Get time of day
        hour = datetime.now().hour
        if 5 <= hour < 12:
            time_of_day = "morning"
        elif 12 <= hour < 17:
            time_of_day = "afternoon"
        elif 17 <= hour < 22:
            time_of_day = "evening"
        else:
            time_of_day = "night"
        
        # Get day type (weekday or weekend)
        weekday = datetime.now().weekday()  # 0=Monday, 6=Sunday
        day_type = "weekend" if weekday >= 5 else "weekday"
        
        return {
            "sleep_hours": sleep_hours,
            "last_workout_type": last_workout_type,
            "workout_intensity": workout_intensity,
            "mood_keywords": mood_keywords,
            "time_of_day": time_of_day,
            "day_type": day_type,
            "recent_stress_indicators": recent_stress_indicators
        }

# Global instance
_context_engine = None

def get_context_engine() -> PersonalContextEngine:
    """Get global PersonalContextEngine instance"""
    global _context_engine
    if _context_engine is None:
        _context_engine = PersonalContextEngine()
    return _context_engine
