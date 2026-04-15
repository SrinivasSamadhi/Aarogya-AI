import sys

# Analytics API endpoints code to insert
analytics_code = '''
# =====================================================
# ANALYTICS ENDPOINTS
# =====================================================
@app.route('/api/analytics/predictions', methods=['GET'])
@token_required
@limiter.limit("30 per minute")
def get_prediction_analytics():
    """
    Get prediction analytics and trends
    ---
    tags:
      - Analytics
    security:
      - Bearer: []
    parameters:
      - in: query
        name: days
        type: integer
        description: Number of days to analyze (default 30)
      - in: query
        name: user_id
        type: integer
        description: Optional - filter by specific user
    responses:
      200:
        description: Analytics data retrieved successfully
    """
    try:
        days = request.args.get('days', default=30, type=int)
        user_id = request.args.get('user_id', type=int) if request.role == 'doctor' else request.user_id
        
        # Get various analytics
        trends = db.get_prediction_trends(days=days, user_id=user_id)
        distribution = db.get_disease_distribution(user_id=user_id)
        
        return jsonify({
            'success': True,
            'trends': trends,
            'distribution': distribution
        })
        
    except Exception as e:
        app.logger.error(traceback.format_exc())
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/analytics/demographics', methods=['GET'])
@limiter.limit("20 per minute")
def get_demographic_analytics():
    """
    Get age and gender-based health analytics (public aggregate data)
    ---
    tags:
      - Analytics
    responses:
      200:
        description: Demographic analytics retrieved successfully
    """
    try:
        demographics = db.get_age_gender_analysis()
        
        return jsonify({
            'success': True,
            'demographics': demographics
        })
        
    except Exception as e:
        app.logger.error(traceback.format_exc())
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/analytics/appointments', methods=['GET'])
@token_required
@limiter.limit("30 per minute")
def get_appointment_analytics():
    """
    Get appointment analytics and metrics
    ---
    tags:
      - Analytics
    security:
      - Bearer: []
    parameters:
      - in: query
        name: doctor_id
        type: integer
        description: Optional - filter by specific doctor (doctors only see their own)
    responses:
      200:
        description: Appointment analytics retrieved successfully
    """
    try:
        # Doctors can only see their own analytics
        doctor_id = None
        if request.role == 'doctor':
            doctor_id = request.doctor_id
        elif 'doctor_id' in request.args:
            doctor_id = request.args.get('doctor_id', type=int)
        
        analytics = db.get_appointment_analytics(doctor_id=doctor_id)
        
        return jsonify({
            'success': True,
            'analytics': analytics
        })
        
    except Exception as e:
        app.logger.error(traceback.format_exc())
        return jsonify({'success': False, 'error': str(e)}), 500

'''

# Read the file
with open('d:/AarogyaAI/backend/app.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

# Insert the analytics code before line 892 (index 891, before # PUBLIC ROUTES)
lines.insert(891, analytics_code)

# Write back
with open('d:/AarogyaAI/backend/app.py', 'w', encoding='utf-8') as f:
    f.writelines(lines)

print("Analytics endpoints added successfully!")
