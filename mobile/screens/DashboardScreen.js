import React, { useState, useEffect, useLayoutEffect } from 'react';
import { View, Text, StyleSheet, ScrollView, RefreshControl, TouchableOpacity, Alert } from 'react-native';
import axios from 'axios';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { LinearGradient } from 'expo-linear-gradient';

// Import reusable components
import BotControls from '../components/BotControls';
import Status from '../components/Status';

const DashboardScreen = ({ navigation }) => {
  const [data, setData] = useState(null);
  const [refreshing, setRefreshing] = useState(false);

  const fetchData = async () => {
    try {
      // Remember to use the correct IP for your local machine if running on a physical device,
      // or 10.0.2.2 for the Android emulator.
      const response = await axios.get('http://10.0.2.2:5000/api/status');
      setData(response.data);
    } catch (error) {
      Alert.alert('Error', 'Could not fetch data from the backend.');
      console.error(error);
    }
  };

  useEffect(() => {
    fetchData(); // Initial fetch
    const intervalId = setInterval(fetchData, 7000); // Fetch every 7 seconds
    return () => clearInterval(intervalId); // Cleanup
  }, []);

  const onRefresh = React.useCallback(() => {
    setRefreshing(true);
    fetchData().then(() => setRefreshing(false));
  }, []);

  const handleLogout = async () => {
    await AsyncStorage.removeItem('isLoggedIn');
    navigation.replace('Login');
  };

  useLayoutEffect(() => {
    navigation.setOptions({
      headerRight: () => (
        <TouchableOpacity onPress={handleLogout} style={{ marginRight: 15 }}>
          <Text style={{ color: '#fff', fontSize: 16 }}>Logout</Text>
        </TouchableOpacity>
      ),
    });
  }, [navigation]);

  return (
    <LinearGradient colors={['#004d00', '#ffffff', '#000000']} style={styles.container}>
      <ScrollView
        contentContainerStyle={styles.scrollView}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} tintColor="#fff" />}
      >
        <View style={styles.card}>
          <Text style={styles.cardTitle}>Bot Status & Control</Text>
          <Status status={data?.bot_status || 'loading...'} />
          <BotControls onAction={fetchData} />
        </View>

        <View style={styles.card}>
          <Text style={styles.cardTitle}>Live Trades</Text>
          {data?.live_trades.length > 0 ? data.live_trades.map(t => (
            <View key={t.id} style={styles.tradeItem}>
              <Text style={styles.tradeText}>{t.symbol} {t.trade_type.toUpperCase()} @ {t.entry_price}</Text>
              <Text style={styles.tradeText}>SL: {t.stop_loss} TP: {t.take_profit}</Text>
            </View>
          )) : <Text style={styles.tradeText}>No live trades.</Text>}
        </View>

        <View style={styles.card}>
          <Text style={styles.cardTitle}>Bot Logs</Text>
          <View style={styles.logsContainer}>
            {data?.logs.length > 0 ? data.logs.map(l => (
              <Text key={l.id} style={[styles.logText, styles[`log${l.level}`]]}>
                [{l.level}] {l.message}
              </Text>
            )) : <Text style={styles.logText}>No logs yet.</Text>}
          </View>
        </View>
      </ScrollView>
    </LinearGradient>
  );
};

const styles = StyleSheet.create({
  container: { flex: 1 },
  scrollView: { padding: 15 },
  card: {
    backgroundColor: 'rgba(0, 0, 0, 0.5)',
    borderRadius: 10,
    padding: 15,
    marginBottom: 15,
  },
  cardTitle: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#fff',
    marginBottom: 10,
    borderBottomWidth: 1,
    borderBottomColor: '#555',
    paddingBottom: 5,
  },
  tradeItem: {
    paddingVertical: 5,
  },
  tradeText: {
    color: '#eee',
    fontSize: 16,
  },
  logsContainer: {
    maxHeight: 200,
  },
  logText: {
    color: '#ccc',
    fontFamily: 'monospace',
    fontSize: 12,
  },
  logSUCCESS: { color: '#28a745' },
  logERROR: { color: '#dc3545' },
  logWARNING: { color: '#ffc107' },
  logINFO: { color: '#17a2b8' },
});

export default DashboardScreen;
