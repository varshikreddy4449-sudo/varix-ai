"""
VARIX Fitness Mode Handler
Handles: Gym, workout, calories, protein, weight, fat loss, muscle, training
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from utils.rule_response import integrate_rule_suggestion
from utils.rule_feedback import capture_rule_feedback, detect_feedback_from_input
from utils.rule_trust import (
    handle_forget_rule_command, handle_consent_response, handle_remember_command
)
from utils.ollama_phrasing import phrase_response

class FitnessMode:
    """
    Fitness Trainer/Nutritionist Mode
    Motivational, energetic, knowledgeable about workouts and nutrition
    """
    
    def __init__(self):
        self.last_suggestion_rule_id = None  # Track last suggested rule for feedback
    
    def process(self, user_input: str) -> str:
        """
        Process fitness and workout queries
        
        Args:
            user_input: User's fitness query
            
        Returns:
            Motivational fitness guidance
        """
        text_lower = user_input.lower()
        
        # Handle rule feedback (accept/reject/ignore)
        if self.last_suggestion_rule_id:
            feedback_type = detect_feedback_from_input(user_input)
            if feedback_type:
                # Explicit feedback: accept or reject
                capture_rule_feedback(self.last_suggestion_rule_id, feedback_type)
            else:
                # No explicit feedback detected: mark as ignored
                capture_rule_feedback(self.last_suggestion_rule_id, "ignored")
            # Clear suggestion tracking after processing feedback
            self.last_suggestion_rule_id = None
        
        # Trust-Based Rule Persistence: Handle "remember this" command
        remember_response = handle_remember_command(user_input)
        if remember_response:
            return remember_response
        
        # Trust-Based Rule Persistence: Handle forget commands (removes rule + feedback)
        forget_rule_response = handle_forget_rule_command(user_input)
        if forget_rule_response:
            return forget_rule_response
        
        # Trust-Based Rule Persistence: Handle consent responses (yes/no to remember pattern)
        consent_response = handle_consent_response(user_input)
        if consent_response:
            return consent_response
        
        # Workout types
        if any(word in text_lower for word in ["gym", "workout", "exercise", "training"]):
            response = self._handle_workout(user_input)
            # Subtly add rule suggestion if available (optional, doesn't override intent)
            if self.last_suggestion_rule_id is None:
                response, rule_id = integrate_rule_suggestion(response, weight_threshold=0.3)
                if rule_id:
                    self.last_suggestion_rule_id = rule_id
            # Ollama phrasing: natural language (HOW to say it)
            response = phrase_response(response, user_input, "fitness")
            return response
        
        # Nutrition queries
        if any(word in text_lower for word in ["diet", "nutrition", "meal", "calories", "protein"]):
            response = self._handle_nutrition(user_input)
            # Ollama phrasing: natural language (HOW to say it)
            response = phrase_response(response, user_input, "fitness")
            return response
        
        # Weight management
        if any(word in text_lower for word in ["weight", "fat loss", "lose weight", "bulk", "lean"]):
            response = self._handle_weight_management(user_input)
            # Ollama phrasing: natural language (HOW to say it)
            response = phrase_response(response, user_input, "fitness")
            return response
        
        # General fitness - default response with optional rule suggestion
        default_response = "I'm your fitness coach! Ask me about workouts, nutrition, weight management, or specific exercises. Let's get fit!"
        
        # Subtly add rule suggestion if available (optional, doesn't override intent)
        if self.last_suggestion_rule_id is None:
            default_response, rule_id = integrate_rule_suggestion(default_response, weight_threshold=0.3)
            if rule_id:
                self.last_suggestion_rule_id = rule_id
        
        # Ollama phrasing: natural language (HOW to say it)
        default_response = phrase_response(default_response, user_input, "fitness")
        return default_response
    
    def _handle_workout(self, user_input: str) -> str:
        """
        Handle workout queries
        
        Args:
            user_input: Workout query
            
        Returns:
            Workout guidance
        """
        text_lower = user_input.lower()
        
        guidance = {
            "beginners": "Start with 3 days/week of basic strength training and cardio. Focus on form over weight!",
            "chest": "Try push-ups, bench press, or cable flyes. 3-4 sets of 8-12 reps. Rest 60-90 seconds between sets.",
            "back": "Rows, pullups, or lat pulldowns. 3-4 sets of 8-12 reps. Engage your lats fully.",
            "legs": "Squats, lunges, or leg press. 4 sets of 8-12 reps. Strong legs are the foundation!",
            "cardio": "Start with 20-30 minutes of running, cycling, or swimming 3x/week. Gradually increase intensity.",
            "stretching": "Spend 10-15 minutes after each workout stretching. Hold each stretch for 30 seconds.",
        }
        
        for key, response in guidance.items():
            if key in text_lower:
                return f"💪 {response}"
        
        return "🏋️  Tell me which muscle group or exercise you want to focus on: chest, back, legs, arms, or cardio!"
    
    def _handle_nutrition(self, user_input: str) -> str:
        """
        Handle nutrition queries
        
        Args:
            user_input: Nutrition query
            
        Returns:
            Nutrition guidance
        """
        text_lower = user_input.lower()
        
        guidance = {
            "protein": "Aim for 0.8-1g per pound of body weight. Sources: chicken, fish, eggs, Greek yogurt, beans.",
            "calories": "Eat at maintenance to build muscle, or create a deficit for fat loss. Track your intake.",
            "carbs": "Eat carbs around your workouts for energy. Whole grains, oats, rice, and sweet potatoes are great.",
            "breakfast": "Start with protein + carbs: eggs with toast, oatmeal with fruit, or Greek yogurt with berries.",
            "meal prep": "Cook proteins and grains in bulk on Sundays. Portion into containers for the week.",
        }
        
        for key, response in guidance.items():
            if key in text_lower:
                return f"🥗 {response}"
        
        return "🍎 Ask me about protein, carbs, meal planning, or specific meals. Nutrition is key to your goals!"
    
    def _handle_weight_management(self, user_input: str) -> str:
        """
        Handle weight and body composition goals
        
        Args:
            user_input: Weight management query
            
        Returns:
            Weight management guidance
        """
        text_lower = user_input.lower()
        
        if "lose" in text_lower or "fat loss" in text_lower:
            return "🔥 Create a 300-500 calorie deficit, do strength training 3x/week + cardio 2x/week, and stay consistent. You got this!"
        
        elif "bulk" in text_lower or "gain" in text_lower:
            return "📈 Eat in a 300-500 calorie surplus, prioritize protein, and lift heavy. Progressive overload is key!"
        
        elif "lean" in text_lower:
            return "💪 Maintain calories, focus on high-protein diet, and do resistance training + light cardio. Build strength while staying lean!"
        
        else:
            return "🎯 My advice: be consistent, track your progress, and don't expect overnight results. Fitness is a lifestyle!"

