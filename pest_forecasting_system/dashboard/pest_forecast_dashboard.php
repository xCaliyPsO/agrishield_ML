<?php
/**
 * Pest Forecast Dashboard for AgriShield
 * Displays pest risk forecasts based on weather and historical data
 */

require_once __DIR__ . '/auth_admin.php';
include 'db.php';

// Check if we need to generate forecast
if (isset($_GET['generate'])) {
    // Create forecast table
    $conn->query("CREATE TABLE IF NOT EXISTS pest_forecasts (
        id INT AUTO_INCREMENT PRIMARY KEY,
        forecast_date DATE NOT NULL,
        pest_type VARCHAR(50) NOT NULL,
        risk_level ENUM('low', 'medium', 'high') NOT NULL,
        risk_score DECIMAL(3,2) NOT NULL,
        weather_temperature DECIMAL(5,2),
        weather_humidity DECIMAL(5,2),
        weather_rainfall DECIMAL(5,2),
        recommendations TEXT,
        confidence DECIMAL(3,2) DEFAULT 0.80,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )");
    
    // Run Python forecasting engine for REAL predictions
    // Try different Python commands for Windows compatibility
    $script_path = __DIR__ . '/generate_real_forecast.py';
    $python_commands = ['python', 'py', 'python3', 'C:\Python\python.exe'];
    
    $forecast_generated = false;
    $forecast_error = null;
    $output = [];
    $return_code = -1;
    
    foreach ($python_commands as $py_cmd) {
        $command = "$py_cmd \"$script_path\" 2>&1";
        exec($command, $output, $return_code);
        
        if ($return_code === 0) {
            $forecast_generated = true;
            break;
        }
    }
    
    if (!$forecast_generated) {
        $forecast_error = "Could not generate forecast. Error: " . implode("\n", $output);
        // Log for debugging
        error_log("Forecast generation failed. Command: $command, Return code: $return_code, Output: " . implode("\n", $output));
    }
}

// Get current forecasts (7 days) - Weekly Report
$forecast_query = "SELECT * FROM pest_forecasts WHERE forecast_date >= CURDATE() AND forecast_date <= DATE_ADD(CURDATE(), INTERVAL 7 DAY) ORDER BY forecast_date ASC, risk_score DESC";
$forecasts = $conn->query($forecast_query);

// Group forecasts by date
$forecasts_by_date = [];
if ($forecasts) {
    while ($row = $forecasts->fetch_assoc()) {
        $date = $row['forecast_date'];
        if (!isset($forecasts_by_date[$date])) {
            $forecasts_by_date[$date] = [];
        }
        $forecasts_by_date[$date][] = $row;
    }
}

// Calculate week date range
$weekStart = date('M d, Y');
$weekEnd = date('M d, Y', strtotime('+7 days'));
$weekRange = "$weekStart - $weekEnd";

// Get today's forecasts for main display
$today_forecast_query = "SELECT * FROM pest_forecasts WHERE forecast_date = CURDATE() ORDER BY risk_score DESC";
$today_forecasts = $conn->query($today_forecast_query);

// Get current weather
$weather_query = "SELECT * FROM weather_current ORDER BY timestamp DESC LIMIT 1";
$weather_result = $conn->query($weather_query);
$weather = $weather_result->fetch_assoc();

?>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Weekly Pest Forecast - AgriShield</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet"/>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.10.5/font/bootstrap-icons.css" rel="stylesheet">
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    <link rel="stylesheet" href="css/mobile-responsive.css">
    <style>
        .forecast-card {
            background: white;
            border-radius: 15px;
            padding: 20px;
            margin-bottom: 20px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.1);
        }
        
        @media (max-width: 767px) {
            .forecast-card {
                padding: 15px;
                border-radius: 10px;
                margin-bottom: 15px;
            }
        }
        
        .weather-card {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border-radius: 15px;
            padding: 20px;
            margin-bottom: 20px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
        }
        
        @media (max-width: 767px) {
            .weather-card {
                padding: 15px;
                border-radius: 10px;
            }
        }
        .pest-risk-card {
            background: white;
            border-radius: 10px;
            padding: 20px;
            margin-bottom: 15px;
            border-left: 5px solid #ddd;
            transition: transform 0.3s;
        }
        .pest-risk-card:hover {
            transform: translateX(5px);
        }
        .risk-high {
            border-left-color: #dc3545;
        }
        .risk-medium {
            border-left-color: #ffc107;
        }
        .risk-low {
            border-left-color: #28a745;
        }
        .risk-badge {
            font-size: 0.9rem;
            padding: 5px 15px;
            border-radius: 20px;
        }
        .risk-badge-high {
            background: #dc3545;
            color: white;
        }
        .risk-badge-medium {
            background: #ffc107;
            color: #000;
        }
        .risk-badge-low {
            background: #28a745;
            color: white;
        }
        .stat-card {
            text-align: center;
            padding: 15px;
        }
        
        @media (max-width: 767px) {
            .stat-card {
                padding: 10px;
                margin-bottom: 10px;
            }
        }
        
        .stat-value {
            font-size: 2rem;
            font-weight: bold;
            margin: 10px 0;
        }
        
        @media (max-width: 767px) {
            .stat-value {
                font-size: 1.5rem;
                margin: 5px 0;
            }
        }
        
        .stat-label {
            font-size: 0.9rem;
            color: rgba(255,255,255,0.8);
        }
        
        @media (max-width: 767px) {
            .stat-label {
                font-size: 0.8rem;
            }
        }
        
        .page-title {
            font-size: 1.8rem;
        }
        
        @media (max-width: 767px) {
            .page-title {
                font-size: 1.3rem;
            }
        }
        .page-title {
            color: white;
            margin-bottom: 30px;
        }
        .generate-btn {
            background: #28a745;
            color: white;
            border: none;
            padding: 10px 30px;
            border-radius: 25px;
            font-weight: bold;
            transition: all 0.3s;
        }
        .generate-btn:hover {
            background: #218838;
            transform: scale(1.05);
        }
    </style>
<?php include 'sidebar.php'; ?>

<div class="content">
    <div class="container-fluid">
        <div class="d-flex justify-content-between align-items-center mb-4 flex-wrap gap-2">
            <div>
                <h1 class="page-title" style="color: #2c3e50; margin: 0;">
                    <i class="fas fa-chart-line"></i> Weekly Pest Forecast
                </h1>
                <p class="text-muted mb-0">7-Day Predictive Outlook: <?php echo $weekRange; ?></p>
            </div>
            <div class="d-flex gap-2">
                <a href="?generate=1" class="btn btn-success">
                    <i class="fas fa-sync-alt"></i> Update Forecast
                </a>
                <button type="button" class="btn btn-outline-primary" data-bs-toggle="modal" data-bs-target="#troubleshootModal">
                    <i class="fas fa-tools"></i> Troubleshoot
                </button>
            </div>
        </div>
            
            <?php if (isset($forecast_generated)): ?>
            <div class="alert alert-success alert-dismissible fade show" role="alert">
                <i class="fas fa-check-circle"></i> Forecast generated successfully using real weather data and pest history!
                <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
            </div>
            <?php endif; ?>
            
            <?php if (isset($forecast_error)): ?>
            <div class="alert alert-danger alert-dismissible fade show" role="alert">
                <i class="fas fa-exclamation-triangle"></i> <?php echo $forecast_error; ?>
                <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
            </div>
            <?php endif; ?>
            
            <!-- Weather Card -->
            <?php if ($weather): ?>
            <div class="weather-card">
                <h4 class="mb-3"><i class="fas fa-cloud-sun"></i> Current Weather Conditions</h4>
                <p class="mb-0" style="opacity: 0.9; font-size: 0.9rem;">
                    <i class="fas fa-calendar-alt"></i> Updated: <?php echo date('l, F d, Y g:i A', strtotime($weather['timestamp'])); ?>
                </p>
                <div class="row mt-4">
                    <div class="col-md-3">
                        <div class="stat-card">
                            <i class="fas fa-temperature-high fa-2x"></i>
                            <div class="stat-value"><?php echo round($weather['temperature'], 1); ?>°C</div>
                            <div class="stat-label">Temperature</div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="stat-card">
                            <i class="fas fa-tint fa-2x"></i>
                            <div class="stat-value"><?php echo $weather['humidity']; ?>%</div>
                            <div class="stat-label">Humidity</div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="stat-card">
                            <i class="fas fa-cloud-rain fa-2x"></i>
                            <div class="stat-value"><?php echo round($weather['rainfall_1h'], 1); ?>mm</div>
                            <div class="stat-label">Rainfall</div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="stat-card">
                            <i class="fas fa-wind fa-2x"></i>
                            <div class="stat-value"><?php echo round($weather['wind_speed'], 1); ?>m/s</div>
                            <div class="stat-label">Wind Speed</div>
                        </div>
                    </div>
                </div>
                <div class="mt-3 text-center">
                    <p class="mb-0"><i class="fas fa-info-circle"></i> <?php echo $weather['weather_description']; ?></p>
                </div>
            </div>
            <?php endif; ?>
            
            <!-- Pest Forecasts -->
            <div class="forecast-card">
                <h4 class="mb-3"><i class="fas fa-bug"></i> Today's Pest Risk - <?php echo date('F d, Y'); ?></h4>
                <p class="text-muted">Current day forecast within this week's analysis</p>
                
                <div class="row mt-4">
                    <?php if ($today_forecasts && $today_forecasts->num_rows > 0): ?>
                        <?php while($forecast = $today_forecasts->fetch_assoc()): ?>
                        <div class="col-md-6">
                            <div class="pest-risk-card risk-<?php echo $forecast['risk_level']; ?>">
                                <div class="d-flex justify-content-between align-items-center">
                                    <div>
                                        <h5 class="mb-1">
                                            <i class="fas fa-spider"></i> 
                                            <?php echo ucwords(str_replace('_', ' ', $forecast['pest_type'])); ?>
                                        </h5>
                                        <p class="text-muted mb-2">Risk Score: <?php echo $forecast['risk_score']; ?></p>
                                    </div>
                                    <div>
                                        <span class="risk-badge risk-badge-<?php echo $forecast['risk_level']; ?>">
                                            <?php echo strtoupper($forecast['risk_level']); ?>
                                        </span>
                                    </div>
                                </div>
                                
                                <div class="mt-3">
                                    <div class="progress" style="height: 10px;">
                                        <div class="progress-bar bg-<?php echo $forecast['risk_level'] == 'high' ? 'danger' : ($forecast['risk_level'] == 'medium' ? 'warning' : 'success'); ?>" 
                                             role="progressbar" 
                                             style="width: <?php echo ($forecast['risk_score'] * 100); ?>%">
                                        </div>
                                    </div>
                                </div>
                                
                                <div class="mt-3">
                                    <small class="text-muted">
                                        <i class="fas fa-info-circle"></i>
                                        <?php if ($forecast['risk_level'] == 'high'): ?>
                                            Immediate action recommended - Monitor fields closely
                                        <?php elseif ($forecast['risk_level'] == 'medium'): ?>
                                            Regular monitoring recommended
                                        <?php else: ?>
                                            Low risk - Continue normal operations
                                        <?php endif; ?>
                                    </small>
                                </div>
                            </div>
                        </div>
                        <?php endwhile; ?>
                    <?php else: ?>
                        <div class="col-12">
                            <div class="alert alert-info">
                                <i class="fas fa-exclamation-circle"></i> No forecast data available. 
                                <a href="?generate=1">Generate forecast now</a>
                            </div>
                        </div>
                    <?php endif; ?>
                </div>
            </div>
            
            <!-- 7-Day Forecast Timeline -->
            <?php if (!empty($forecasts_by_date)): ?>
            <div class="forecast-card">
                <h4 class="mb-3"><i class="fas fa-calendar-week"></i> Weekly Forecast Timeline</h4>
                <p class="text-muted">Next 7 Days Pest Risk Predictions (<?php echo $weekRange; ?>)</p>
                
                <div class="table-responsive">
                    <table class="table table-hover">
                        <thead class="table-light">
                            <tr>
                                <th>Date</th>
                                <th>Weather</th>
                                <th>High Risk Pests</th>
                                <th>Overall Risk</th>
                            </tr>
                        </thead>
                        <tbody>
                            <?php foreach ($forecasts_by_date as $date => $day_forecasts): ?>
                            <tr>
                                <td><strong><?php echo date('M d, D', strtotime($date)); ?></strong></td>
                                <td>
                                    <small>
                                        🌡️ <?php echo round($day_forecasts[0]['weather_temperature'], 1); ?>°C<br>
                                        💧 <?php echo round($day_forecasts[0]['weather_humidity']); ?>%
                                    </small>
                                </td>
                                <td>
                                    <?php
                                    $high_risk_pests = array_filter($day_forecasts, function($f) {
                                        return $f['risk_level'] == 'high';
                                    });
                                    if (count($high_risk_pests) > 0):
                                        foreach ($high_risk_pests as $pest):
                                            echo '<span class="badge bg-danger me-1">' . ucwords(str_replace('_', ' ', $pest['pest_type'])) . '</span>';
                                        endforeach;
                                    else:
                                        echo '<span class="badge bg-success">Low-Medium</span>';
                                    endif;
                                    ?>
                                </td>
                                <td>
                                    <?php
                                    $avg_risk = array_sum(array_column($day_forecasts, 'risk_score')) / count($day_forecasts);
                                    if ($avg_risk >= 0.7):
                                        echo '<span class="badge bg-danger">HIGH</span>';
                                    elseif ($avg_risk >= 0.4):
                                        echo '<span class="badge bg-warning text-dark">MEDIUM</span>';
                                    else:
                                        echo '<span class="badge bg-success">LOW</span>';
                                    endif;
                                    ?>
                                </td>
                            </tr>
                            <?php endforeach; ?>
                        </tbody>
                    </table>
                </div>
            </div>
            <?php endif; ?>
            
            <!-- Weekly Summary Stats -->
            <div class="forecast-card">
                <h4 class="mb-3"><i class="fas fa-chart-bar"></i> Weekly Risk Summary</h4>
                <p class="text-muted">Overall pest risk assessment for the week</p>
                
                <div class="row mt-3">
                    <?php
                    // Calculate weekly statistics
                    $high_risk_days = 0;
                    $medium_risk_days = 0;
                    $low_risk_days = 0;
                    
                    foreach ($forecasts_by_date as $date => $day_forecasts) {
                        $avg_risk = array_sum(array_column($day_forecasts, 'risk_score')) / count($day_forecasts);
                        if ($avg_risk >= 0.7) $high_risk_days++;
                        elseif ($avg_risk >= 0.4) $medium_risk_days++;
                        else $low_risk_days++;
                    }
                    
                    $total_days = count($forecasts_by_date);
                    $overall_week_risk = 'medium';
                    if ($high_risk_days >= 4) $overall_week_risk = 'high';
                    elseif ($high_risk_days <= 1 && $medium_risk_days <= 2) $overall_week_risk = 'low';
                    ?>
                    
                    <div class="col-md-3">
                        <div class="text-center p-3 bg-light rounded">
                            <h2 class="text-<?php echo $overall_week_risk == 'high' ? 'danger' : ($overall_week_risk == 'medium' ? 'warning' : 'success'); ?>">
                                <?php echo strtoupper($overall_week_risk); ?>
                            </h2>
                            <p class="text-muted mb-0">Overall Week Risk</p>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="text-center p-3 bg-danger bg-opacity-10 rounded">
                            <h2 class="text-danger"><?php echo $high_risk_days; ?></h2>
                            <p class="text-muted mb-0">High Risk Days</p>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="text-center p-3 bg-warning bg-opacity-10 rounded">
                            <h2 class="text-warning"><?php echo $medium_risk_days; ?></h2>
                            <p class="text-muted mb-0">Medium Risk Days</p>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="text-center p-3 bg-success bg-opacity-10 rounded">
                            <h2 class="text-success"><?php echo $low_risk_days; ?></h2>
                            <p class="text-muted mb-0">Low Risk Days</p>
                        </div>
                    </div>
                </div>
            </div>
            
            <!-- Recommendations -->
            <div class="forecast-card">
                <h4 class="mb-3"><i class="fas fa-lightbulb"></i> Weekly Recommendations</h4>
                <p class="text-muted">Action items for this week based on forecast and weather conditions</p>
                <ul class="list-group">
                    <?php if ($weather && $weather['humidity'] >= 75): ?>
                    <li class="list-group-item">
                        <i class="fas fa-check-circle text-success"></i>
                        High humidity detected - Ensure proper field drainage to reduce pest breeding
                    </li>
                    <?php endif; ?>
                    
                    <?php if ($weather && $weather['temperature'] >= 28): ?>
                    <li class="list-group-item">
                        <i class="fas fa-check-circle text-success"></i>
                        Warm temperatures favor pest activity - Increase monitoring frequency
                    </li>
                    <?php endif; ?>
                    
                    <li class="list-group-item">
                        <i class="fas fa-check-circle text-success"></i>
                        Conduct daily field inspections for early pest detection
                    </li>
                    
                    <li class="list-group-item">
                        <i class="fas fa-check-circle text-success"></i>
                        Maintain field sanitation and remove crop debris
                    </li>
                    
                    <li class="list-group-item">
                        <i class="fas fa-check-circle text-success"></i>
                        Consider biological control methods before chemical treatments
                    </li>
                </ul>
            </div>
            
            <!-- SMS Blast Section -->
            <div class="forecast-card">
                <h4 class="mb-3"><i class="fas fa-sms"></i> Send SMS Alert to Farmers</h4>
                <p class="text-muted">Notify all approved farmers about this week's pest forecast and risks</p>
                
                <?php
                // Get SMS statistics
                $sms_farmer_count = 0;
                $sms_query = "SELECT COUNT(*) as count FROM farmer f 
                             LEFT JOIN profile p ON f.profile_id = p.profile_id 
                             WHERE f.Phone_Number IS NOT NULL 
                             AND f.Phone_Number != '' 
                             AND p.status = 'approved'";
                $sms_result = $conn->query($sms_query);
                if ($sms_result) {
                    $sms_farmer_count = $sms_result->fetch_assoc()['count'];
                }
                
                // Check for last SMS blast
                $last_sms = null;
                $table_check = $conn->query("SHOW TABLES LIKE 'sms_blast_log'");
                if ($table_check && $table_check->num_rows > 0) {
                    $last_sms_query = "SELECT * FROM sms_blast_log ORDER BY blast_date DESC LIMIT 1";
                    $last_sms_result = $conn->query($last_sms_query);
                    $last_sms = ($last_sms_result && $last_sms_result->num_rows > 0) ? $last_sms_result->fetch_assoc() : null;
                }
                ?>
                
                <div class="row mb-3">
                    <div class="col-md-4">
                        <div class="text-center p-3 bg-light rounded">
                            <i class="fas fa-users fa-2x text-success mb-2"></i>
                            <h3 class="mb-0"><?php echo $sms_farmer_count; ?></h3>
                            <small class="text-muted">Approved Farmers</small>
                        </div>
                    </div>
                    <div class="col-md-4">
                        <div class="text-center p-3 bg-light rounded">
                            <i class="fas fa-chart-line fa-2x text-<?php echo !empty($forecasts_by_date) ? 'success' : 'warning'; ?> mb-2"></i>
                            <h3 class="mb-0"><?php echo !empty($forecasts_by_date) ? 'YES' : 'NO'; ?></h3>
                            <small class="text-muted">Forecast Available</small>
                        </div>
                    </div>
                    <div class="col-md-4">
                        <div class="text-center p-3 bg-light rounded">
                            <i class="fas fa-history fa-2x text-info mb-2"></i>
                            <h3 class="mb-0"><?php echo $last_sms ? date('M d', strtotime($last_sms['blast_date'])) : 'Never'; ?></h3>
                            <small class="text-muted">Last SMS Blast</small>
                        </div>
                    </div>
                </div>
                
                <?php if ($sms_farmer_count > 0): ?>
                    <div class="alert alert-info">
                        <i class="fas fa-info-circle"></i>
                        <strong>Ready to send!</strong> The SMS will include:
                        <ul class="mb-0 mt-2">
                            <li>Current pest detection status (last 7 days)</li>
                            <li>This week's forecast predictions (next 7 days)</li>
                            <li>Risk level assessment (SAFE to CRITICAL)</li>
                            <li>Actionable recommendations for farmers</li>
                        </ul>
                    </div>
                    
                    <div class="d-grid gap-2">
                        <a href="sms_manual_send.php" class="btn btn-lg btn-primary">
                            <i class="fas fa-sms"></i> Go to SMS Blast Center
                        </a>
                        <button type="button" class="btn btn-lg btn-success" onclick="sendQuickSMS()">
                            <i class="fas fa-paper-plane"></i> Quick Send SMS to <?php echo $sms_farmer_count; ?> Farmers
                        </button>
                    </div>
                    
                    <div id="smsResult" class="mt-3"></div>
                    
                <?php else: ?>
                    <div class="alert alert-warning">
                        <i class="fas fa-exclamation-triangle"></i>
                        <strong>No approved farmers found.</strong><br>
                        Please approve pending farmers in <a href="registrants.php" class="alert-link">Registrants</a> first.
                    </div>
                <?php endif; ?>
            </div>
            
    </div>
</div>

<!-- Troubleshoot Modal -->
<div class="modal fade" id="troubleshootModal" tabindex="-1" aria-labelledby="troubleshootModalLabel" aria-hidden="true">
  <div class="modal-dialog modal-lg">
    <div class="modal-content">
      <div class="modal-header bg-primary text-white">
        <h5 class="modal-title" id="troubleshootModalLabel"><i class="fas fa-tools"></i> Forecast Generation Troubleshooting</h5>
        <button type="button" class="btn-close btn-close-white" data-bs-dismiss="modal" aria-label="Close"></button>
      </div>
      <div class="modal-body">
        <h6 class="mb-3">System Status</h6>
        
        <div class="list-group mb-3">
          <div class="list-group-item">
            <div class="d-flex justify-content-between align-items-center">
              <span><i class="fas fa-database"></i> Database Connection</span>
              <span class="badge bg-<?php echo $conn->ping() ? 'success' : 'danger'; ?>">
                <?php echo $conn->ping() ? 'Connected' : 'Failed'; ?>
              </span>
            </div>
          </div>
          
          <div class="list-group-item">
            <div class="d-flex justify-content-between align-items-center">
              <span><i class="fas fa-table"></i> Forecast Table</span>
              <?php
              $table_check = $conn->query("SHOW TABLES LIKE 'pest_forecasts'");
              $table_exists = $table_check && $table_check->num_rows > 0;
              ?>
              <span class="badge bg-<?php echo $table_exists ? 'success' : 'warning'; ?>">
                <?php echo $table_exists ? 'Exists' : 'Not Created'; ?>
              </span>
            </div>
          </div>
          
          <div class="list-group-item">
            <div class="d-flex justify-content-between align-items-center">
              <span><i class="fas fa-file-code"></i> Python Script</span>
              <span class="badge bg-<?php echo file_exists('generate_real_forecast.py') ? 'success' : 'danger'; ?>">
                <?php echo file_exists('generate_real_forecast.py') ? 'Found' : 'Missing'; ?>
              </span>
            </div>
          </div>
          
          <div class="list-group-item">
            <div class="d-flex justify-content-between align-items-center">
              <span><i class="fas fa-cloud"></i> Weather Data</span>
              <?php
              $weather_check = $conn->query("SELECT COUNT(*) as cnt FROM weather_current");
              $has_weather = $weather_check && $weather_check->fetch_assoc()['cnt'] > 0;
              ?>
              <span class="badge bg-<?php echo $has_weather ? 'success' : 'warning'; ?>">
                <?php echo $has_weather ? 'Available' : 'No Data'; ?>
              </span>
            </div>
          </div>
        </div>
        
        <h6 class="mb-3">Quick Actions</h6>
        
        <div class="d-grid gap-2">
          <button type="button" class="btn btn-primary" onclick="testPython()">
            <i class="fas fa-flask"></i> Test Python Connection
          </button>
          
          <a href="run_forecast_now.py" target="_blank" class="btn btn-info">
            <i class="fas fa-external-link-alt"></i> Run Script Manually
          </a>
          
          <button type="button" class="btn btn-warning" onclick="generateSampleData()">
            <i class="fas fa-database"></i> Generate Sample Forecast Data
          </button>
        </div>
        
        <div id="testResult" class="mt-3"></div>
        
        <hr>
        
        <h6 class="mb-2">Manual Command</h6>
        <p class="small text-muted">Run this in your terminal/command prompt:</p>
        <div class="bg-dark text-light p-2 rounded">
          <code>cd <?php echo __DIR__; ?> && python generate_real_forecast.py</code>
        </div>
        
        <p class="small text-muted mt-2">Or try:</p>
        <div class="bg-dark text-light p-2 rounded">
          <code>py generate_real_forecast.py</code>
        </div>
      </div>
      <div class="modal-footer">
        <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Close</button>
      </div>
    </div>
  </div>
</div>

<script>
function testPython() {
  const resultDiv = document.getElementById('testResult');
  resultDiv.innerHTML = '<div class="alert alert-info"><i class="fas fa-spinner fa-spin"></i> Testing...</div>';
  
  fetch('test_python_forecast.php')
    .then(response => response.json())
    .then(data => {
      if (data.success) {
        resultDiv.innerHTML = `<div class="alert alert-success"><i class="fas fa-check-circle"></i> ${data.message}</div>`;
      } else {
        resultDiv.innerHTML = `<div class="alert alert-danger"><i class="fas fa-exclamation-circle"></i> ${data.message}</div>`;
      }
    })
    .catch(error => {
      resultDiv.innerHTML = `<div class="alert alert-danger"><i class="fas fa-times-circle"></i> Error: ${error}</div>`;
    });
}

function generateSampleData() {
  if (!confirm('This will create sample forecast data for testing. Continue?')) return;
  
  const resultDiv = document.getElementById('testResult');
  resultDiv.innerHTML = '<div class="alert alert-info"><i class="fas fa-spinner fa-spin"></i> Generating sample data...</div>';
  
  fetch('generate_sample_forecast.php')
    .then(response => response.json())
    .then(data => {
      if (data.success) {
        resultDiv.innerHTML = `<div class="alert alert-success"><i class="fas fa-check-circle"></i> ${data.message}<br><small>Refresh the page to see results.</small></div>`;
        setTimeout(() => location.reload(), 2000);
      } else {
        resultDiv.innerHTML = `<div class="alert alert-danger"><i class="fas fa-exclamation-circle"></i> ${data.message}</div>`;
      }
    })
    .catch(error => {
      resultDiv.innerHTML = `<div class="alert alert-danger"><i class="fas fa-times-circle"></i> Error: ${error}</div>`;
    });
}

function sendQuickSMS() {
  if (!confirm('This will send SMS to all approved farmers with the current forecast. Continue?')) return;
  
  const resultDiv = document.getElementById('smsResult');
  resultDiv.innerHTML = '<div class="alert alert-info"><i class="fas fa-spinner fa-spin"></i> Sending SMS blast... This may take a moment.</div>';
  
  // Scroll to result
  resultDiv.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  
  fetch('sms_quick_send_api.php', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ action: 'send_sms' })
  })
    .then(response => response.json())
    .then(data => {
      if (data.success) {
        resultDiv.innerHTML = `
          <div class="alert alert-success">
            <i class="fas fa-check-circle"></i> 
            <strong>SMS Blast Completed!</strong><br>
            <div class="mt-2">
              <strong>✅ Successfully Sent:</strong> ${data.sent_count}<br>
              <strong>❌ Failed:</strong> ${data.failed_count}<br>
              <strong>📊 Success Rate:</strong> ${data.success_rate}%
            </div>
            ${data.message ? '<div class="mt-2"><small>' + data.message + '</small></div>' : ''}
          </div>
        `;
      } else {
        resultDiv.innerHTML = `
          <div class="alert alert-danger">
            <i class="fas fa-exclamation-circle"></i> 
            <strong>SMS Blast Failed</strong><br>
            ${data.message || 'Unknown error occurred'}
            ${data.error ? '<div class="mt-2"><small>' + data.error + '</small></div>' : ''}
          </div>
        `;
      }
    })
    .catch(error => {
      resultDiv.innerHTML = `
        <div class="alert alert-danger">
          <i class="fas fa-times-circle"></i> 
          <strong>Error sending SMS</strong><br>
          ${error.toString()}
        </div>
      `;
    });
}
</script>
    
<script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>



