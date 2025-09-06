import React, { useState } from 'react';
import { View, TouchableOpacity, Text, StyleSheet, Alert } from 'react-native';
import axios from 'axios';

const BotControls = ({ onAction }) => {
  const [loading, setLoading] = useState(null); // 'start' or 'stop'

  const handleAction = async (action) => {
    setLoading(action);
    try {
      await axios.post(`http://10.0.2.2:5000/api/${action}`);
      Alert.alert('Success', `Bot ${action} command sent successfully.`);
      // Refresh data in the parent component after a short delay
      setTimeout(onAction, 1000);
    } catch (err) {
      const msg = err.response?.data?.message || `Failed to ${action} bot.`;
      Alert.alert('Error', msg);
    } finally {
      setLoading(null);
    }
  };

  return (
    <View style={styles.container}>
      <TouchableOpacity
        style={[styles.button, styles.startButton]}
        onPress={() => handleAction('start')}
        disabled={loading}
      >
        <Text style={styles.buttonText}>{loading === 'start' ? 'Starting...' : 'Start Bot'}</Text>
      </TouchableOpacity>
      <TouchableOpacity
        style={[styles.button, styles.stopButton]}
        onPress={() => handleAction('stop')}
        disabled={loading}
      >
        <Text style={styles.buttonText}>{loading === 'stop' ? 'Stopping...' : 'Stop Bot'}</Text>
      </TouchableOpacity>
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    flexDirection: 'row',
    justifyContent: 'space-around',
    marginTop: 10,
  },
  button: {
    paddingVertical: 12,
    paddingHorizontal: 30,
    borderRadius: 8,
    alignItems: 'center',
    justifyContent: 'center',
  },
  startButton: {
    backgroundColor: '#28a745',
  },
  stopButton: {
    backgroundColor: '#dc3545',
  },
  buttonText: {
    color: '#fff',
    fontSize: 16,
    fontWeight: 'bold',
  },
});

export default BotControls;
