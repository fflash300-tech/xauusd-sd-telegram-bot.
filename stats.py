"""
Statistics Module
Advanced performance tracking, analytics, and reporting
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
import logging

from storage import get_trading_statistics, get_open_trades, db

logger = logging.getLogger(__name__)

class PerformanceAnalyzer:
    """Advanced performance analysis and statistics"""
    
    def __init__(self):
        pass
    
    def get_comprehensive_stats(self, days: int = 30) -> Dict:
        """Get comprehensive trading statistics"""
        
        try:
            # Get basic stats from storage
            basic_stats = get_trading_statistics(days)
            
            # Get detailed trade data
            trades = self._get_detailed_trades(days)
            
            if not trades:
                return self._empty_stats_template()
            
            # Calculate advanced metrics
            advanced_metrics = self._calculate_advanced_metrics(trades)
            
            # Calculate risk metrics
            risk_metrics = self._calculate_risk_metrics(trades)
            
            # Calculate time-based analysis
            time_analysis = self._calculate_time_analysis(trades)
            
            # Calculate zone performance
            zone_performance = self._calculate_zone_performance(trades)
            
            # Combine all metrics
            comprehensive_stats = {
                'period_days': days,
                'generated_at': datetime.now().isoformat(),
                'basic_metrics': basic_stats,
                'advanced_metrics': advanced_metrics,
                'risk_metrics': risk_metrics,
                'time_analysis': time_analysis,
                'zone_performance': zone_performance,
                'trade_details': trades[-10:] if len(trades) > 10 else trades  # Last 10 trades
            }
            
            return comprehensive_stats
            
        except Exception as e:
            logger.error(f"Error getting comprehensive stats: {e}")
            return self._empty_stats_template()
    
    def _get_detailed_trades(self, days: int) -> List[Dict]:
        """Get detailed trade data with additional metrics"""
        
        try:
            # Get trades from database
            trades = db.get_trade_history(limit=1000)
            
            # Filter by date
            cutoff_date = datetime.now() - timedelta(days=days)
            
            detailed_trades = []
            for trade in trades:
                if trade.get('exit_time'):
                    exit_time = datetime.fromisoformat(trade['exit_time'])
                    if exit_time >= cutoff_date:
                        # Add calculated fields
                        trade['duration_hours'] = self._calculate_trade_duration(trade)
                        trade['r_multiple'] = self._calculate_r_multiple(trade)
                        trade['mae'] = self._calculate_mae(trade)  # Maximum Adverse Excursion
                        trade['mfe'] = self._calculate_mfe(trade)  # Maximum Favorable Excursion
                        
                        detailed_trades.append(trade)
            
            return detailed_trades
            
        except Exception as e:
            logger.error(f"Error getting detailed trades: {e}")
            return []
    
    def _calculate_trade_duration(self, trade: Dict) -> float:
        """Calculate trade duration in hours"""
        
        try:
            if trade.get('entry_time') and trade.get('exit_time'):
                entry = datetime.fromisoformat(trade['entry_time'])
                exit = datetime.fromisoformat(trade['exit_time'])
                duration = exit - entry
                return duration.total_seconds() / 3600
            return 0.0
            
        except Exception:
            return 0.0
    
    def _calculate_r_multiple(self, trade: Dict) -> float:
        """Calculate R-multiple (profit/loss relative to initial risk)"""
        
        try:
            if trade.get('profit_loss') is not None and trade.get('entry_price') and trade.get('stop_loss'):
                risk = abs(trade['entry_price'] - trade['stop_loss'])
                if risk > 0:
                    return trade['profit_loss'] / (risk * trade.get('lot_size', 1))
            return 0.0
            
        except Exception:
            return 0.0
    
    def _calculate_mae(self, trade: Dict) -> float:
        """Calculate Maximum Adverse Excursion (placeholder)"""
        # In a full implementation, this would require tick data
        return 0.0
    
    def _calculate_mfe(self, trade: Dict) -> float:
        """Calculate Maximum Favorable Excursion (placeholder)"""
        # In a full implementation, this would require tick data
        return 0.0
    
    def _calculate_advanced_metrics(self, trades: List[Dict]) -> Dict:
        """Calculate advanced performance metrics"""
        
        try:
            if not trades:
                return {}
            
            profits = [t['profit_loss'] for t in trades if t.get('profit_loss')]
            durations = [t['duration_hours'] for t in trades if t.get('duration_hours')]
            r_multiples = [t['r_multiple'] for t in trades if t.get('r_multiple')]
            
            # Return metrics
            returns = [p for p in profits if p != 0]
            if returns:
                total_return = sum(returns)
                avg_return = np.mean(returns)
                std_return = np.std(returns)
                
                # Sharpe ratio (annualized)
                sharpe_ratio = (avg_return / std_return) * np.sqrt(252) if std_return > 0 else 0.0
                
                # Sortino ratio (downside deviation)
                negative_returns = [r for r in returns if r < 0]
                downside_std = np.std(negative_returns) if negative_returns else 0.0
                sortino_ratio = (avg_return / downside_std) * np.sqrt(252) if downside_std > 0 else 0.0
                
                # Calmar ratio (return / max drawdown)
                max_drawdown = self._calculate_max_drawdown(profits)
                calmar_ratio = (total_return / abs(max_drawdown)) if max_drawdown != 0 else 0.0
            else:
                sharpe_ratio = sortino_ratio = calmar_ratio = 0.0
                avg_return = std_return = max_drawdown = 0.0
            
            # R-multiple analysis
            if r_multiples:
                avg_r_multiple = np.mean(r_multiples)
                positive_r = [r for r in r_multiples if r > 0]
                negative_r = [r for r in r_multiples if r < 0]
                
                expectancy = np.mean(r_multiples) if r_multiples else 0.0
            else:
                avg_r_multiple = expectancy = 0.0
                positive_r = negative_r = []
            
            # Duration analysis
            if durations:
                avg_duration = np.mean(durations)
                median_duration = np.median(durations)
            else:
                avg_duration = median_duration = 0.0
            
            return {
                'sharpe_ratio': round(sharpe_ratio, 3),
                'sortino_ratio': round(sortino_ratio, 3),
                'calmar_ratio': round(calmar_ratio, 3),
                'expectancy': round(expectancy, 3),
                'average_r_multiple': round(avg_r_multiple, 3),
                'max_drawdown': round(max_drawdown, 2),
                'average_duration_hours': round(avg_duration, 2),
                'median_duration_hours': round(median_duration, 2),
                'return_volatility': round(std_return, 2),
                'positive_r_multiples': len(positive_r),
                'negative_r_multiples': len(negative_r)
            }
            
        except Exception as e:
            logger.error(f"Error calculating advanced metrics: {e}")
            return {}
    
    def _calculate_max_drawdown(self, profits: List[float]) -> float:
        """Calculate maximum drawdown from profit series"""
        
        try:
            if not profits:
                return 0.0
            
            # Calculate cumulative returns
            cumulative = np.cumsum(profits)
            
            # Calculate running maximum
            running_max = np.maximum.accumulate(cumulative)
            
            # Calculate drawdown
            drawdown = cumulative - running_max
            
            # Return maximum drawdown (most negative value)
            return float(np.min(drawdown))
            
        except Exception:
            return 0.0
    
    def _calculate_risk_metrics(self, trades: List[Dict]) -> Dict:
        """Calculate risk-related metrics"""
        
        try:
            if not trades:
                return {}
            
            profits = [t['profit_loss'] for t in trades if t.get('profit_loss')]
            
            if not profits:
                return {}
            
            # Value at Risk (VaR) - 95% confidence
            var_95 = np.percentile(profits, 5) if len(profits) > 1 else 0.0
            
            # Conditional Value at Risk (CVaR) - expected loss beyond VaR
            var_losses = [p for p in profits if p <= var_95]
            cvar_95 = np.mean(var_losses) if var_losses else 0.0
            
            # Maximum loss
            max_loss = min(profits) if profits else 0.0
            
            # Risk-adjusted return metrics
            total_return = sum(profits)
            negative_returns = [p for p in profits if p < 0]
            
            # Recovery factor (total return / max drawdown)
            max_dd = abs(self._calculate_max_drawdown(profits))
            recovery_factor = total_return / max_dd if max_dd > 0 else 0.0
            
            # Pain ratio (return / average drawdown)
            drawdowns = []
            cumulative = np.cumsum(profits)
            running_max = np.maximum.accumulate(cumulative)
            for i, cum in enumerate(cumulative):
                dd = running_max[i] - cum
                if dd > 0:
                    drawdowns.append(dd)
            
            avg_drawdown = np.mean(drawdowns) if drawdowns else 0.0
            pain_ratio = total_return / avg_drawdown if avg_drawdown > 0 else 0.0
            
            return {
                'var_95': round(var_95, 2),
                'cvar_95': round(cvar_95, 2),
                'max_loss': round(max_loss, 2),
                'recovery_factor': round(recovery_factor, 3),
                'pain_ratio': round(pain_ratio, 3),
                'average_drawdown': round(avg_drawdown, 2),
                'total_drawdown_periods': len(drawdowns)
            }
            
        except Exception as e:
            logger.error(f"Error calculating risk metrics: {e}")
            return {}
    
    def _calculate_time_analysis(self, trades: List[Dict]) -> Dict:
        """Analyze time-based patterns in trading performance"""
        
        try:
            if not trades:
                return {}
            
            # Group trades by hour, day of week, etc.
            hourly_performance = {}
            daily_performance = {}
            monthly_performance = {}
            
            for trade in trades:
                if trade.get('entry_time') and trade.get('profit_loss'):
                    entry_time = datetime.fromisoformat(trade['entry_time'])
                    profit = trade['profit_loss']
                    
                    # Hour analysis
                    hour = entry_time.hour
                    if hour not in hourly_performance:
                        hourly_performance[hour] = []
                    hourly_performance[hour].append(profit)
                    
                    # Day of week analysis
                    day = entry_time.strftime('%A')
                    if day not in daily_performance:
                        daily_performance[day] = []
                    daily_performance[day].append(profit)
                    
                    # Month analysis
                    month = entry_time.strftime('%B')
                    if month not in monthly_performance:
                        monthly_performance[month] = []
                    monthly_performance[month].append(profit)
            
            # Calculate averages
            best_hour = max(hourly_performance.items(), 
                           key=lambda x: np.mean(x[1])) if hourly_performance else (0, [0])
            worst_hour = min(hourly_performance.items(), 
                            key=lambda x: np.mean(x[1])) if hourly_performance else (0, [0])
            
            best_day = max(daily_performance.items(), 
                          key=lambda x: np.mean(x[1])) if daily_performance else ("", [0])
            worst_day = min(daily_performance.items(), 
                           key=lambda x: np.mean(x[1])) if daily_performance else ("", [0])
            
            return {
                'best_hour': {
                    'hour': best_hour[0],
                    'avg_profit': round(np.mean(best_hour[1]), 2),
                    'trade_count': len(best_hour[1])
                },
                'worst_hour': {
                    'hour': worst_hour[0],
                    'avg_profit': round(np.mean(worst_hour[1]), 2),
                    'trade_count': len(worst_hour[1])
                },
                'best_day': {
                    'day': best_day[0],
                    'avg_profit': round(np.mean(best_day[1]), 2),
                    'trade_count': len(best_day[1])
                },
                'worst_day': {
                    'day': worst_day[0],
                    'avg_profit': round(np.mean(worst_day[1]), 2),
                    'trade_count': len(worst_day[1])
                },
                'hourly_distribution': {str(k): len(v) for k, v in hourly_performance.items()},
                'daily_distribution': {k: len(v) for k, v in daily_performance.items()}
            }
            
        except Exception as e:
            logger.error(f"Error calculating time analysis: {e}")
            return {}
    
    def _calculate_zone_performance(self, trades: List[Dict]) -> Dict:
        """Analyze performance by zone type and strength"""
        
        try:
            if not trades:
                return {}
            
            zone_stats = {
                'supply': {'major': [], 'minor': []},
                'demand': {'major': [], 'minor': []}
            }
            
            # Get zone information from database for each trade
            for trade in trades:
                if trade.get('zone_id') and trade.get('profit_loss'):
                    # Get zone details (simplified - in reality you'd query the zones table)
                    zone_type = 'supply' if 'supply' in trade['zone_id'] else 'demand'
                    zone_strength = 'major' if 'major' in trade.get('zone_id', '') else 'minor'
                    
                    zone_stats[zone_type][zone_strength].append(trade['profit_loss'])
            
            # Calculate performance by zone type/strength
            results = {}
            for zone_type in ['supply', 'demand']:
                for strength in ['major', 'minor']:
                    profits = zone_stats[zone_type][strength]
                    if profits:
                        results[f"{zone_type}_{strength}"] = {
                            'total_trades': len(profits),
                            'winning_trades': len([p for p in profits if p > 0]),
                            'win_rate': len([p for p in profits if p > 0]) / len(profits) * 100,
                            'total_profit': sum(profits),
                            'average_profit': np.mean(profits)
                        }
            
            return results
            
        except Exception as e:
            logger.error(f"Error calculating zone performance: {e}")
            return {}
    
    def _empty_stats_template(self) -> Dict:
        """Return empty stats template"""
        
        return {
            'period_days': 0,
            'generated_at': datetime.now().isoformat(),
            'basic_metrics': {
                'total_trades': 0,
                'win_rate': 0.0,
                'total_profit': 0.0
            },
            'advanced_metrics': {},
            'risk_metrics': {},
            'time_analysis': {},
            'zone_performance': {},
            'trade_details': []
        }
    
    def generate_performance_report(self, days: int = 30) -> str:
        """Generate a formatted performance report"""
        
        try:
            stats = self.get_comprehensive_stats(days)
            
            report = f"""
📊 **Performance Report** ({days} days)
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

**📈 Basic Metrics:**
• Total Trades: {stats['basic_metrics'].get('total_trades', 0)}
• Win Rate: {stats['basic_metrics'].get('win_rate', 0):.1f}%
• Total Profit: ${stats['basic_metrics'].get('total_profit', 0):.2f}

**🎯 Advanced Metrics:**
• Sharpe Ratio: {stats['advanced_metrics'].get('sharpe_ratio', 0):.3f}
• Expectancy: {stats['advanced_metrics'].get('expectancy', 0):.3f}R
• Max Drawdown: ${stats['advanced_metrics'].get('max_drawdown', 0):.2f}
• Avg Duration: {stats['advanced_metrics'].get('average_duration_hours', 0):.1f}h

**⚠️ Risk Metrics:**
• VaR (95%): ${stats['risk_metrics'].get('var_95', 0):.2f}
• Max Loss: ${stats['risk_metrics'].get('max_loss', 0):.2f}
• Recovery Factor: {stats['risk_metrics'].get('recovery_factor', 0):.3f}

**⏰ Time Analysis:**
• Best Hour: {stats['time_analysis'].get('best_hour', {}).get('hour', 'N/A')}:00 (${stats['time_analysis'].get('best_hour', {}).get('avg_profit', 0):.2f} avg)
• Best Day: {stats['time_analysis'].get('best_day', {}).get('day', 'N/A')} (${stats['time_analysis'].get('best_day', {}).get('avg_profit', 0):.2f} avg)

**📍 Zone Performance:**
            """
            
            for zone_key, zone_data in stats['zone_performance'].items():
                report += f"• {zone_key.replace('_', ' ').title()}: {zone_data['total_trades']} trades, {zone_data['win_rate']:.1f}% win rate\n"
            
            return report
            
        except Exception as e:
            logger.error(f"Error generating performance report: {e}")
            return "❌ Error generating performance report"

class RealTimeAnalytics:
    """Real-time analytics and monitoring"""
    
    def __init__(self):
        self.analyzer = PerformanceAnalyzer()
    
    def get_current_status(self) -> Dict:
        """Get current trading status and key metrics"""
        
        try:
            # Get open trades
            open_trades = get_open_trades()
            
            # Get recent performance
            recent_stats = self.analyzer.get_comprehensive_stats(7)  # Last 7 days
            
            # Calculate current exposure
            total_exposure = sum(
                abs(trade.get('entry_price', 0) * trade.get('lot_size', 0)) 
                for trade in open_trades
            )
            
            # Get current drawdown (simplified)
            current_drawdown = 0.0  # Would need real-time equity calculation
            
            return {
                'timestamp': datetime.now().isoformat(),
                'open_trades': len(open_trades),
                'total_exposure': total_exposure,
                'current_drawdown': current_drawdown,
                'recent_performance': {
                    'win_rate_7d': recent_stats['basic_metrics'].get('win_rate', 0),
                    'total_profit_7d': recent_stats['basic_metrics'].get('total_profit', 0),
                    'trade_count_7d': recent_stats['basic_metrics'].get('total_trades', 0)
                },
                'risk_status': self._assess_risk_status(open_trades, recent_stats)
            }
            
        except Exception as e:
            logger.error(f"Error getting current status: {e}")
            return {'error': str(e)}
    
    def _assess_risk_status(self, open_trades: List[Dict], recent_stats: Dict) -> str:
        """Assess current risk status"""
        
        try:
            # Simple risk assessment
            open_count = len(open_trades)
            max_trades = 9  # 3 zones × 3 trades
            
            recent_drawdown = abs(recent_stats['advanced_metrics'].get('max_drawdown', 0))
            max_acceptable_drawdown = 1000  # $1000
            
            if open_count >= max_trades:
                return "HIGH - Maximum trades reached"
            elif recent_drawdown > max_acceptable_drawdown:
                return "HIGH - Excessive drawdown"
            elif open_count > 6:
                return "MEDIUM - High exposure"
            else:
                return "LOW - Normal operation"
                
        except Exception:
            return "UNKNOWN"

# Global instances
performance_analyzer = PerformanceAnalyzer()
realtime_analytics = RealTimeAnalytics()

# Convenience functions
def get_performance_stats(days: int = 30) -> Dict:
    """Get comprehensive performance statistics"""
    return performance_analyzer.get_comprehensive_stats(days)

def generate_report(days: int = 30) -> str:
    """Generate formatted performance report"""
    return performance_analyzer.generate_performance_report(days)

def get_current_status() -> Dict:
    """Get current trading status"""
    return realtime_analytics.get_current_status()