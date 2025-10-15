<?php
/**
 * Pest Forecast API for AgriShield
 * Provides pest forecasting endpoints
 */

header('Content-Type: application/json');
header('Access-Control-Allow-Origin: *');
header('Access-Control-Allow-Methods: GET, POST, OPTIONS');
header('Access-Control-Allow-Headers: Content-Type');

// Handle preflight OPTIONS request
if ($_SERVER['REQUEST_METHOD'] === 'OPTIONS') {
    exit(0);
}

// Database configuration - using local credentials from db.php
include 'db.php';
$DB_HOST = $servername;
$DB_USER = $username;
$DB_PASS = $password;
$DB_NAME = $dbname;

try {
    $conn = new mysqli($DB_HOST, $DB_USER, $DB_PASS, $DB_NAME);
    
    if ($conn->connect_error) {
        throw new Exception("Database connection failed: " . $conn->connect_error);
    }
    
    $method = $_SERVER['REQUEST_METHOD'];
    $path = $_GET['action'] ?? '';
    
    switch ($method) {
        case 'GET':
            handleGetRequest($conn, $path);
            break;
        case 'POST':
            handlePostRequest($conn, $path);
            break;
        default:
            sendResponse(['error' => 'Method not allowed'], 405);
    }
    
} catch (Exception $e) {
    sendResponse(['error' => $e->getMessage()], 500);
} finally {
    if (isset($conn)) {
        $conn->close();
    }
}

function handleGetRequest($conn, $action) {
    switch ($action) {
        case 'current':
            getCurrentPestForecast($conn);
            break;
        case 'history':
            getForecastHistory($conn);
            break;
        case 'generate':
            generateNewForecast();
            break;
        case 'risk-assessment':
            getRiskAssessment($conn);
            break;
        case 'recommendations':
            getRecommendations($conn);
            break;
        default:
            sendResponse(['error' => 'Invalid action'], 400);
    }
}

function handlePostRequest($conn, $action) {
    switch ($action) {
        case 'generate':
            generateForecastFromRequest($conn);
            break;
        default:
            sendResponse(['error' => 'Invalid action'], 400);
    }
}

function getCurrentPestForecast($conn) {
    try {
        $days = $_GET['days'] ?? 7;
        
        // Get latest forecast data
        $query = "
            SELECT 
                forecast_date,
                pest_type,
                risk_level,
                risk_score,
                confidence,
                weather_temperature,
                weather_humidity,
                weather_rainfall,
                recommendations
            FROM pest_forecasts 
            WHERE forecast_date >= CURDATE() 
            AND forecast_date <= DATE_ADD(CURDATE(), INTERVAL ? DAY)
            ORDER BY forecast_date ASC, pest_type ASC
        ";
        
        $stmt = $conn->prepare($query);
        $stmt->bind_param("i", $days);
        $stmt->execute();
        $result = $stmt->get_result();
        
        $forecast_data = [];
        while ($row = $result->fetch_assoc()) {
            $date = $row['forecast_date'];
            if (!isset($forecast_data[$date])) {
                $forecast_data[$date] = [
                    'date' => $date,
                    'weather' => [
                        'temperature' => $row['weather_temperature'],
                        'humidity' => $row['weather_humidity'],
                        'rainfall' => $row['weather_rainfall']
                    ],
                    'pest_risks' => [],
                    'recommendations' => json_decode($row['recommendations'], true) ?? []
                ];
            }
            
            $forecast_data[$date]['pest_risks'][$row['pest_type']] = [
                'risk_level' => $row['risk_level'],
                'risk_score' => $row['risk_score'],
                'confidence' => $row['confidence']
            ];
        }
        
        // Calculate overall risk for each day
        foreach ($forecast_data as $date => &$day_data) {
            $risk_scores = array_column($day_data['pest_risks'], 'risk_score');
            $overall_score = count($risk_scores) > 0 ? array_sum($risk_scores) / count($risk_scores) : 0.5;
            
            if ($overall_score >= 0.7) {
                $overall_level = 'high';
            } elseif ($overall_score >= 0.4) {
                $overall_level = 'medium';
            } else {
                $overall_level = 'low';
            }
            
            $day_data['overall_risk'] = [
                'level' => $overall_level,
                'score' => round($overall_score, 2)
            ];
        }
        
        sendResponse([
            'status' => 'success',
            'forecast_days' => $days,
            'generated_at' => date('Y-m-d H:i:s'),
            'daily_forecasts' => array_values($forecast_data)
        ]);
        
    } catch (Exception $e) {
        sendResponse(['error' => 'Failed to get pest forecast: ' . $e->getMessage()], 500);
    }
}

function getForecastHistory($conn) {
    try {
        $days = $_GET['days'] ?? 30;
        
        $query = "
            SELECT 
                DATE(created_at) as date,
                COUNT(*) as forecast_count,
                AVG(risk_score) as avg_risk_score,
                pest_type
            FROM pest_forecasts 
            WHERE created_at >= DATE_SUB(NOW(), INTERVAL ? DAY)
            GROUP BY DATE(created_at), pest_type
            ORDER BY date DESC
        ";
        
        $stmt = $conn->prepare($query);
        $stmt->bind_param("i", $days);
        $stmt->execute();
        $result = $stmt->get_result();
        
        $history = [];
        while ($row = $result->fetch_assoc()) {
            $date = $row['date'];
            if (!isset($history[$date])) {
                $history[$date] = [
                    'date' => $date,
                    'pests' => []
                ];
            }
            
            $history[$date]['pests'][$row['pest_type']] = [
                'forecast_count' => $row['forecast_count'],
                'avg_risk_score' => round($row['avg_risk_score'], 2)
            ];
        }
        
        sendResponse([
            'status' => 'success',
            'history_days' => $days,
            'forecast_history' => array_values($history)
        ]);
        
    } catch (Exception $e) {
        sendResponse(['error' => 'Failed to get forecast history: ' . $e->getMessage()], 500);
    }
}

function generateNewForecast() {
    try {
        // Run Python forecasting engine
        $command = "python pest_forecasting_engine.py 2>&1";
        $output = shell_exec($command);
        
        if ($output === null) {
            throw new Exception("Failed to execute forecasting engine");
        }
        
        // Check if forecast was generated successfully
        if (strpos($output, 'Forecast complete') !== false) {
            sendResponse([
                'status' => 'success',
                'message' => 'New forecast generated successfully',
                'output' => $output
            ]);
        } else {
            sendResponse([
                'status' => 'error',
                'message' => 'Forecast generation failed',
                'output' => $output
            ], 500);
        }
        
    } catch (Exception $e) {
        sendResponse(['error' => 'Failed to generate forecast: ' . $e->getMessage()], 500);
    }
}

function getRiskAssessment($conn) {
    try {
        // Get current weather data
        $weather_query = "
            SELECT 
                temperature,
                humidity,
                wind_speed,
                rainfall_1h,
                pressure,
                cloudiness,
                weather_description
            FROM weather_current 
            ORDER BY timestamp DESC 
            LIMIT 1
        ";
        
        $weather_result = $conn->query($weather_query);
        $weather_data = $weather_result->fetch_assoc();
        
        if (!$weather_data) {
            sendResponse(['error' => 'No current weather data available'], 404);
            return;
        }
        
        // Get latest pest detection data
        $pest_query = "
            SELECT 
                classification_json,
                created_at
            FROM images_inbox 
            WHERE classification_json IS NOT NULL 
            AND classification_json != ''
            ORDER BY created_at DESC 
            LIMIT 10
        ";
        
        $pest_result = $conn->query($pest_query);
        $recent_detections = [];
        
        while ($row = $pest_result->fetch_assoc()) {
            $classification = json_decode($row['classification_json'], true);
            if (isset($classification['pest_counts'])) {
                $recent_detections[] = [
                    'date' => $row['created_at'],
                    'pest_counts' => $classification['pest_counts']
                ];
            }
        }
        
        // Calculate risk assessment
        $risk_assessment = calculateRiskAssessment($weather_data, $recent_detections);
        
        sendResponse([
            'status' => 'success',
            'assessment_date' => date('Y-m-d H:i:s'),
            'current_weather' => $weather_data,
            'recent_detections' => $recent_detections,
            'risk_assessment' => $risk_assessment
        ]);
        
    } catch (Exception $e) {
        sendResponse(['error' => 'Failed to get risk assessment: ' . $e->getMessage()], 500);
    }
}

function calculateRiskAssessment($weather_data, $recent_detections) {
    $risk_levels = ['low', 'medium', 'high'];
    $pest_types = ['rice_bug', 'green_leaf_hopper', 'black_bug', 'brown_plant_hopper'];
    
    $assessment = [
        'overall_risk' => 'low',
        'risk_factors' => [],
        'pest_risks' => []
    ];
    
    // Weather-based risk factors
    $temp = $weather_data['temperature'];
    $humidity = $weather_data['humidity'];
    $rainfall = $weather_data['rainfall_1h'];
    
    $risk_score = 0;
    
    if ($temp >= 28 && $temp <= 35) {
        $risk_score += 0.3;
        $assessment['risk_factors'][] = 'Optimal temperature for pest activity';
    }
    
    if ($humidity >= 75) {
        $risk_score += 0.3;
        $assessment['risk_factors'][] = 'High humidity favorable for pest reproduction';
    }
    
    if ($rainfall > 5) {
        $risk_score += 0.2;
        $assessment['risk_factors'][] = 'Rainfall may increase pest activity';
    }
    
    // Recent detection analysis
    if (!empty($recent_detections)) {
        $total_recent_pests = 0;
        foreach ($recent_detections as $detection) {
            $total_recent_pests += array_sum($detection['pest_counts']);
        }
        
        if ($total_recent_pests > 10) {
            $risk_score += 0.4;
            $assessment['risk_factors'][] = 'High pest activity detected recently';
        } elseif ($total_recent_pests > 5) {
            $risk_score += 0.2;
            $assessment['risk_factors'][] = 'Moderate pest activity detected recently';
        }
    }
    
    // Determine overall risk level
    if ($risk_score >= 0.7) {
        $assessment['overall_risk'] = 'high';
    } elseif ($risk_score >= 0.4) {
        $assessment['overall_risk'] = 'medium';
    }
    
    $assessment['risk_score'] = round($risk_score, 2);
    
    // Individual pest risks
    foreach ($pest_types as $pest_type) {
        $pest_risk = calculatePestRisk($pest_type, $weather_data, $recent_detections);
        $assessment['pest_risks'][$pest_type] = $pest_risk;
    }
    
    return $assessment;
}

function calculatePestRisk($pest_type, $weather_data, $recent_detections) {
    $risk_score = 0.3; // Base risk
    
    $temp = $weather_data['temperature'];
    $humidity = $weather_data['humidity'];
    
    // Pest-specific risk calculations
    switch ($pest_type) {
        case 'rice_bug':
            if ($temp >= 28 && $temp <= 32 && $humidity >= 70) {
                $risk_score = 0.8;
            }
            break;
        case 'green_leaf_hopper':
            if ($temp >= 25 && $temp <= 30 && $humidity >= 75) {
                $risk_score = 0.7;
            }
            break;
        case 'black_bug':
            if ($temp >= 25 && $temp <= 33 && $humidity >= 80) {
                $risk_score = 0.9;
            }
            break;
        case 'brown_plant_hopper':
            if ($temp >= 24 && $temp <= 32 && $humidity >= 75) {
                $risk_score = 0.6;
            }
            break;
    }
    
    // Check recent detections
    if (!empty($recent_detections)) {
        foreach ($recent_detections as $detection) {
            if (isset($detection['pest_counts'][$pest_type]) && $detection['pest_counts'][$pest_type] > 0) {
                $risk_score += 0.2;
            }
        }
    }
    
    $risk_score = min(1.0, $risk_score);
    
    if ($risk_score >= 0.7) {
        $risk_level = 'high';
    } elseif ($risk_score >= 0.4) {
        $risk_level = 'medium';
    } else {
        $risk_level = 'low';
    }
    
    return [
        'risk_level' => $risk_level,
        'risk_score' => round($risk_score, 2),
        'confidence' => 0.8
    ];
}

function getRecommendations($conn) {
    try {
        // Get latest forecast
        $query = "
            SELECT 
                pest_type,
                risk_level,
                recommendations
            FROM pest_forecasts 
            WHERE forecast_date = CURDATE()
            AND risk_level IN ('medium', 'high')
            ORDER BY risk_score DESC
        ";
        
        $result = $conn->query($query);
        $recommendations = [];
        
        while ($row = $result->fetch_assoc()) {
            $pest_recommendations = json_decode($row['recommendations'], true) ?? [];
            $recommendations[] = [
                'pest_type' => $row['pest_type'],
                'risk_level' => $row['risk_level'],
                'recommendations' => $pest_recommendations
            ];
        }
        
        sendResponse([
            'status' => 'success',
            'date' => date('Y-m-d'),
            'active_recommendations' => $recommendations
        ]);
        
    } catch (Exception $e) {
        sendResponse(['error' => 'Failed to get recommendations: ' . $e->getMessage()], 500);
    }
}

function sendResponse($data, $status_code = 200) {
    http_response_code($status_code);
    echo json_encode($data);
    exit;
}
?>





