import React from 'react';
import { NavigationContainer } from '@react-navigation/native';
import { createStackNavigator } from '@react-navigation/stack';

// Import screens
import LoginScreen from './screens/LoginScreen';
import DashboardScreen from './screens/DashboardScreen';

// --- Explanation for Beginners ---
// What is this file?
// This is the root component of our mobile app. Its primary job is to set up and manage the
// navigation for the entire application.
//
// How does it work?
// 1. It uses the `@react-navigation` library, which is the standard way to handle screen-to-screen
//    navigation in React Native apps.
// 2. A `NavigationContainer` is the root component that wraps the entire app and manages the
//    navigation state.
// 3. A `StackNavigator` is one type of navigator. It works like a stack of cards, where new screens
//    are pushed on top of the stack, and pressing the "back" button pops them off.
// 4. We define our screens inside the `Stack.Navigator`. We give each screen a `name` (which we use
//    to navigate to it) and tell it which `component` to render for that screen.
// 5. `initialRouteName="Login"` tells the navigator to show the `LoginScreen` when the app first opens.

// Create the stack navigator
const Stack = createStackNavigator();

export default function App() {
  return (
    <NavigationContainer>
      <Stack.Navigator
        initialRouteName="Login"
        screenOptions={{
          headerStyle: {
            backgroundColor: '#1a1a1a', // Dark header
          },
          headerTintColor: '#fff', // White header text
          headerTitleStyle: {
            fontWeight: 'bold',
          },
        }}
      >
        <Stack.Screen
          name="Login"
          component={LoginScreen}
          options={{ title: 'Bot Login' }}
        />
        <Stack.Screen
          name="Dashboard"
          component={DashboardScreen}
          options={{ title: 'Bot Dashboard' }}
        />
      </Stack.Navigator>
    </NavigationContainer>
  );
}
