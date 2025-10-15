<?php
/**
 * Pest Infestation Level Calculator
 * Based on Economic Threshold Levels (ETL) for rice pests in the Philippines
 * References: PhilRice, IRRI pest management guidelines
 */

class PestInfestationCalculator {
    
    /**
     * Pest-specific thresholds (pests per detection)
     * Based on agricultural research for rice fields
     */
    private static $thresholds = [
        'Rice_Bug' => [
            'safe' => 2,
            'low' => 5,
            'moderate' => 10,
            'high' => 20
        ],
        'black-bug' => [
            'safe' => 2,
            'low' => 5,
            'moderate' => 10,
            'high' => 20
        ],
        'brown_hopper' => [
            'safe' => 1,        // More aggressive pest
            'low' => 3,
            'moderate' => 6,
            'high' => 15
        ],
        'green_hopper' => [
            'safe' => 1,        // Virus vector - lower threshold
            'low' => 2,
            'moderate' => 4,
            'high' => 10
        ]
    ];
    
    /**
     * Pest danger weights (used for mixed infestations)
     */
    private static $weights = [
        'Rice_Bug' => 1.0,
        'black-bug' => 1.2,
        'brown_hopper' => 1.5,
        'green_hopper' => 2.0    // Highest weight due to virus transmission
    ];
    
    /**
     * Calculate infestation level from pest counts
     * 
     * @param array $pestCounts Array of pest_name => count
     * @return array ['level', 'severity', 'color', 'icon', 'action', 'risk', 'dominant_pest']
     */
    public static function calculateLevel($pestCounts) {
        if (empty($pestCounts)) {
            $result = self::getLevel('safe');
            $result['dominant_pest'] = 'No pests';
            $result['dominant_count'] = 0;
            $result['total_count'] = 0;
            $result['weighted_score'] = 0;
            return $result;
        }
        
        $totalPests = array_sum($pestCounts);
        
        // No pests detected
        if ($totalPests === 0) {
            $result = self::getLevel('safe');
            $result['dominant_pest'] = 'No pests';
            $result['dominant_count'] = 0;
            $result['total_count'] = 0;
            $result['weighted_score'] = 0;
            return $result;
        }
        
        // Find dominant pest (highest count)
        arsort($pestCounts);
        $dominantPest = array_key_first($pestCounts);
        $dominantCount = $pestCounts[$dominantPest];
        
        // Calculate weighted score for mixed infestations
        $weightedScore = 0;
        foreach ($pestCounts as $pest => $count) {
            if ($count > 0 && isset(self::$weights[$pest])) {
                $weightedScore += $count * self::$weights[$pest];
            }
        }
        
        // Determine level based on dominant pest thresholds
        $thresholds = self::$thresholds[$dominantPest] ?? self::$thresholds['Rice_Bug'];
        
        $level = 'safe';
        if ($dominantCount > $thresholds['high'] || $weightedScore > 30) {
            $level = 'critical';
        } elseif ($dominantCount > $thresholds['moderate'] || $weightedScore > 15) {
            $level = 'high';
        } elseif ($dominantCount > $thresholds['low'] || $weightedScore > 8) {
            $level = 'moderate';
        } elseif ($dominantCount > $thresholds['safe'] || $weightedScore > 3) {
            $level = 'low';
        }
        
        $result = self::getLevel($level);
        $result['dominant_pest'] = self::formatPestName($dominantPest);
        $result['dominant_count'] = $dominantCount;
        $result['total_count'] = $totalPests;
        $result['weighted_score'] = round($weightedScore, 1);
        
        return $result;
    }
    
    /**
     * Get level details
     */
    private static function getLevel($level) {
        $levels = [
            'safe' => [
                'level' => 'SAFE',
                'severity' => 0,
                'color' => '#4CAF50',
                'bg_color' => '#e8f5e9',
                'icon' => '🟢',
                'emoji' => '✅',
                'action' => 'Continue regular monitoring',
                'timeframe' => 'Check weekly',
                'risk' => 'No immediate risk',
                'treatment' => 'No treatment needed'
            ],
            'low' => [
                'level' => 'LOW',
                'severity' => 1,
                'color' => '#FFC107',
                'bg_color' => '#fff8e1',
                'icon' => '🟡',
                'emoji' => '⚠️',
                'action' => 'Watch closely and monitor daily',
                'timeframe' => 'Check in 2-3 days',
                'risk' => 'Minor damage possible',
                'treatment' => 'Prepare for possible intervention'
            ],
            'moderate' => [
                'level' => 'MODERATE',
                'severity' => 2,
                'color' => '#FF9800',
                'bg_color' => '#fff3e0',
                'icon' => '🟠',
                'emoji' => '⚠️',
                'action' => 'Prepare treatment plan',
                'timeframe' => 'Treat within 3-5 days',
                'risk' => 'Yield loss possible if untreated',
                'treatment' => 'Apply recommended pesticide'
            ],
            'high' => [
                'level' => 'HIGH',
                'severity' => 3,
                'color' => '#F44336',
                'bg_color' => '#ffebee',
                'icon' => '🔴',
                'emoji' => '🚨',
                'action' => 'Apply treatment immediately',
                'timeframe' => 'Treat within 24-48 hours',
                'risk' => 'Significant yield loss expected',
                'treatment' => 'Systemic insecticide required'
            ],
            'critical' => [
                'level' => 'CRITICAL',
                'severity' => 4,
                'color' => '#B71C1C',
                'bg_color' => '#ffcdd2',
                'icon' => '⚫',
                'emoji' => '🆘',
                'action' => 'URGENT: Treat immediately!',
                'timeframe' => 'Treat NOW (within 12 hours)',
                'risk' => 'Severe crop damage imminent',
                'treatment' => 'Emergency pest control measures'
            ]
        ];
        
        return $levels[$level] ?? $levels['safe'];
    }
    
    /**
     * Format pest name for display
     */
    private static function formatPestName($pestName) {
        $names = [
            'Rice_Bug' => 'Rice Bug',
            'black-bug' => 'Black Bug',
            'brown_hopper' => 'Brown Plant Hopper',
            'green_hopper' => 'Green Leaf Hopper',
            // Old names for compatibility
            'rice_bug' => 'Rice Bug',
            'black_bug' => 'Black Bug',
            'brown_plant_hopper' => 'Brown Plant Hopper',
            'green_leaf_hopper' => 'Green Leaf Hopper'
        ];
        
        return $names[$pestName] ?? ucwords(str_replace(['_', '-'], ' ', $pestName));
    }
    
    /**
     * Get pest-specific recommendations
     */
    public static function getPestRecommendations($pestName) {
        $recommendations = [
            'Rice_Bug' => [
                'treatment' => 'Apply Carbaryl dust or Fipronil bait',
                'timing' => 'Best applied during tillering stage',
                'prevention' => 'Remove alternate hosts and weeds',
                'monitoring' => 'Check grain filling stage carefully'
            ],
            'black-bug' => [
                'treatment' => 'Carbaryl dust or Fipronil bait',
                'timing' => 'Apply during tillering to maturity',
                'prevention' => 'Maintain proper water management',
                'monitoring' => 'Hand pick in small infestations'
            ],
            'brown_hopper' => [
                'treatment' => 'Systemic insecticides (Imidacloprid)',
                'timing' => 'Apply at first sign of hopperburn',
                'prevention' => 'Avoid excessive nitrogen fertilizer',
                'monitoring' => 'Check for hopperburn symptoms daily',
                'warning' => 'Can cause rapid crop damage!'
            ],
            'green_hopper' => [
                'treatment' => 'Systemic insecticides immediately',
                'timing' => 'Early application critical',
                'prevention' => 'Use resistant varieties',
                'monitoring' => 'Check for virus symptoms (tungro)',
                'warning' => 'VIRUS VECTOR - High priority!'
            ]
        ];
        
        // Map old names to new
        $pestMapping = [
            'rice_bug' => 'Rice_Bug',
            'black_bug' => 'black-bug',
            'brown_plant_hopper' => 'brown_hopper',
            'green_leaf_hopper' => 'green_hopper'
        ];
        
        $mappedPest = $pestMapping[$pestName] ?? $pestName;
        return $recommendations[$mappedPest] ?? [];
    }
    
    /**
     * Get pest damages and diseases (hardcoded - always available)
     */
    public static function getPestDamages($pestName) {
        $damages = [
            'Rice_Bug' => [
                'damage_type' => 'Sucking pest',
                'symptoms' => [
                    'Unfilled or partially filled grains',
                    'White earheads in severe infestations',
                    'Stunted growth',
                    'Grain discoloration and spotting',
                    'Reduced grain weight'
                ],
                'affected_stage' => 'Tillering and grain filling stage',
                'economic_impact' => 'Can cause 10-40% yield loss if untreated',
                'diseases_transmitted' => 'None directly, but creates entry points for fungal infections'
            ],
            'black-bug' => [
                'damage_type' => 'Sucking pest',
                'symptoms' => [
                    'Stunted plant growth',
                    'White earheads',
                    'Reduced grain filling',
                    'Yellowing of leaves',
                    'Plant wilting in severe cases'
                ],
                'affected_stage' => 'Tillering to maturity',
                'economic_impact' => 'Can cause 15-50% yield loss',
                'diseases_transmitted' => 'Weakens plant, making it susceptible to fungal and bacterial infections'
            ],
            'brown_hopper' => [
                'damage_type' => 'Sucking pest and virus vector',
                'symptoms' => [
                    'Hopperburn (yellowing and wilting of plants)',
                    'Complete drying of plants in circular patches',
                    'Stunted growth',
                    'Reduced tillering',
                    'Plant death in severe infestations'
                ],
                'affected_stage' => 'All growth stages',
                'economic_impact' => 'Can cause 20-100% yield loss - VERY DESTRUCTIVE!',
                'diseases_transmitted' => 'Rice Ragged Stunt Virus (RRSV) and Rice Grassy Stunt Virus (RGSV)'
            ],
            'green_hopper' => [
                'damage_type' => 'Sucking pest and MAJOR virus vector',
                'symptoms' => [
                    'Hopperburn (yellowing and drying of leaves)',
                    'Stunted plant growth',
                    'Yellow-orange leaf discoloration',
                    'Reduced tillering'
                ],
                'affected_stage' => 'Vegetative stage',
                'economic_impact' => 'Can cause 10-100% yield loss (especially with virus transmission)',
                'diseases_transmitted' => 'Rice Tungro Virus (most serious!) - causes stunting, yellowing, reduced tillering, and often complete crop failure'
            ]
        ];
        
        // Map old names to new
        $pestMapping = [
            'rice_bug' => 'Rice_Bug',
            'black_bug' => 'black-bug',
            'brown_plant_hopper' => 'brown_hopper',
            'green_leaf_hopper' => 'green_hopper'
        ];
        
        $mappedPest = $pestMapping[$pestName] ?? $pestName;
        return $damages[$mappedPest] ?? null;
    }
    
    /**
     * Get treatment recommendations for a specific pest
     */
    public static function getTreatmentRecommendations($pestName) {
        $treatments = [
            'Rice_Bug' => [
                'chemical' => [
                    'Carbaryl 5% dust',
                    'Fipronil 0.3G bait',
                    'Dinotefuran 20SG'
                ],
                'biological' => [
                    'Encourage natural predators (spiders, wasps)',
                    'Use pheromone traps'
                ],
                'cultural' => [
                    'Remove weeds and alternate hosts',
                    'Synchronous planting in the area',
                    'Proper field sanitation'
                ]
            ],
            'black-bug' => [
                'chemical' => [
                    'Carbaryl 5% dust',
                    'Fipronil bait',
                    'Dinotefuran granules'
                ],
                'biological' => [
                    'Hand picking in small areas',
                    'Use of ducks in flooded fields'
                ],
                'cultural' => [
                    'Proper water management',
                    'Remove stubble after harvest',
                    'Avoid over-fertilization'
                ]
            ],
            'brown_hopper' => [
                'chemical' => [
                    'Imidacloprid 17.8SL',
                    'Buprofezin 25SC',
                    'Pymetrozine 50WG'
                ],
                'biological' => [
                    'Protect natural enemies (spiders, wasps, bugs)',
                    'Avoid broad-spectrum insecticides'
                ],
                'cultural' => [
                    'Avoid excessive nitrogen fertilizer',
                    'Use resistant varieties',
                    'Alternate wetting and drying',
                    'Light traps for monitoring'
                ]
            ],
            'green_hopper' => [
                'chemical' => [
                    'Imidacloprid (systemic)',
                    'Buprofezin',
                    'Fipronil seed treatment'
                ],
                'biological' => [
                    'Preserve natural enemies',
                    'Use resistant varieties (CRITICAL!)'
                ],
                'cultural' => [
                    'Remove weeds (alternate hosts)',
                    'Roguing (remove infected plants immediately)',
                    'Synchronous planting',
                    'Use tungro-resistant varieties'
                ]
            ]
        ];
        
        $pestMapping = [
            'rice_bug' => 'Rice_Bug',
            'black_bug' => 'black-bug',
            'brown_plant_hopper' => 'brown_hopper',
            'green_leaf_hopper' => 'green_hopper'
        ];
        
        $mappedPest = $pestMapping[$pestName] ?? $pestName;
        return $treatments[$mappedPest] ?? null;
    }
}
?>

