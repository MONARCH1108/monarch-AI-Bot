
import { StyleSheet, Text, View, StatusBar, ScrollView } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

const Home = () => {
    return (
        <SafeAreaView style={styles.container}>
            <StatusBar barStyle="light-content" backgroundColor="#0B0B0B" />

            {/* Header */}
            <View style={styles.header}>
                <View>
                    <Text style={styles.logo}>MONARCH</Text>
                    <Text style={styles.tagline}>INTELLIGENCE REDEFINED</Text>
                </View>
                <View style={styles.profile}>
                    <Text style={styles.profileText}>M</Text>
                </View>
            </View>

            {/* Scrollable Body */}
            <ScrollView
                style={styles.scrollView}
                contentContainerStyle={styles.body}
                showsVerticalScrollIndicator={false}
            >
                <Text style={styles.greeting}>WELCOME BACK</Text>

                <Text style={styles.heading}>
                    Think beyond.{'\n'}
                    <Text style={styles.goldText}>Achieve more.</Text>
                </Text>

                <Text style={styles.description}>
                    Your personal intelligence companion.
                    Everything you need, all in one place.
                </Text>

                <View style={styles.card}>
                    <View style={styles.cardHeader}>
                        <Text style={styles.cardLabel}>YOUR WORKSPACE</Text>
                        <View style={styles.status}>
                            <View style={styles.statusDot} />
                            <Text style={styles.statusText}>ONLINE</Text>
                        </View>
                    </View>

                    <Text style={styles.cardTitle}>Monarch AI</Text>

                    <Text style={styles.cardDescription}>
                        Research, create, analyse and explore
                        new possibilities with AI.
                    </Text>

                    <View style={styles.cardLine} />

                    <Text style={styles.cardFooter}>
                        EXPLORE YOUR WORKSPACE →
                    </Text>
                </View>

                <Text style={styles.sectionTitle}>QUICK ACCESS</Text>

                <View style={styles.quickAccess}>
                    <View style={styles.quickCard}>
                        <Text style={styles.quickIcon}>✦</Text>
                        <Text style={styles.quickTitle}>AI Assistant</Text>
                        <Text style={styles.quickSubtitle}>Start a conversation</Text>
                    </View>

                    <View style={styles.quickCard}>
                        <Text style={styles.quickIcon}>◈</Text>
                        <Text style={styles.quickTitle}>Finance</Text>
                        <Text style={styles.quickSubtitle}>Explore markets</Text>
                    </View>
                </View>

                {/* Additional content to demonstrate scrolling */}
                <Text style={styles.sectionTitle}>EXPLORE MONARCH</Text>

                <View style={styles.exploreCard}>
                    <Text style={styles.quickIcon}>◎</Text>
                    <Text style={styles.quickTitle}>Research & Analysis</Text>
                    <Text style={styles.quickSubtitle}>
                        Explore insights and discover information.
                    </Text>
                </View>

                <View style={styles.exploreCard}>
                    <Text style={styles.quickIcon}>◇</Text>
                    <Text style={styles.quickTitle}>Your Conversations</Text>
                    <Text style={styles.quickSubtitle}>
                        Continue where you left off.
                    </Text>
                </View>

                <View style={styles.exploreCard}>
                    <Text style={styles.quickIcon}>✧</Text>
                    <Text style={styles.quickTitle}>Discover</Text>
                    <Text style={styles.quickSubtitle}>
                        Explore more of what Monarch can do.
                    </Text>
                </View>

            </ScrollView>

            {/* Fixed Footer */}
            <View style={styles.footer}>
                <Text style={styles.footerText}>MONARCH AI BOT</Text>
                <Text style={styles.footerVersion}>VERSION 1.0</Text>
            </View>
        </SafeAreaView>
    );
};

export default Home;

const styles = StyleSheet.create({
    container: {
        flex: 1,
        backgroundColor: '#0B0B0B',
    },
    header: {
        height: 76,
        paddingHorizontal: 24,
        flexDirection: 'row',
        alignItems: 'center',
        justifyContent: 'space-between',
        borderBottomWidth: 1,
        borderBottomColor: '#252525',
    },
    logo: {
        color: '#D4AF37',
        fontSize: 22,
        fontWeight: '800',
        letterSpacing: 3,
    },
    tagline: {
        color: '#777777',
        fontSize: 8,
        letterSpacing: 2,
        marginTop: 4,
    },
    profile: {
        width: 38,
        height: 38,
        borderRadius: 19,
        borderWidth: 1,
        borderColor: '#D4AF37',
        alignItems: 'center',
        justifyContent: 'center',
        backgroundColor: '#1B1912',
    },
    profileText: {
        color: '#D4AF37',
        fontSize: 16,
        fontWeight: 'bold',
    },
    scrollView: {
        flex: 1,
    },
    body: {
        paddingHorizontal: 24,
        paddingTop: 42,
        paddingBottom: 40,
    },
    greeting: {
        color: '#D4AF37',
        fontSize: 11,
        fontWeight: '600',
        letterSpacing: 3,
        marginBottom: 16,
    },
    heading: {
        color: '#FFFFFF',
        fontSize: 35,
        fontWeight: '700',
        lineHeight: 45,
    },
    goldText: {
        color: '#D4AF37',
    },
    description: {
        color: '#999999',
        fontSize: 14,
        lineHeight: 23,
        marginTop: 14,
        maxWidth: 290,
    },
    card: {
        backgroundColor: '#171717',
        borderWidth: 1,
        borderColor: '#393225',
        borderRadius: 14,
        padding: 20,
        marginTop: 38,
    },
    cardHeader: {
        flexDirection: 'row',
        justifyContent: 'space-between',
        alignItems: 'center',
    },
    cardLabel: {
        color: '#888888',
        fontSize: 9,
        letterSpacing: 2,
        fontWeight: '600',
    },
    status: {
        flexDirection: 'row',
        alignItems: 'center',
        gap: 6,
    },
    statusDot: {
        width: 6,
        height: 6,
        borderRadius: 3,
        backgroundColor: '#D4AF37',
    },
    statusText: {
        color: '#D4AF37',
        fontSize: 9,
        letterSpacing: 1,
    },
    cardTitle: {
        color: '#FFFFFF',
        fontSize: 23,
        fontWeight: '700',
        marginTop: 25,
    },
    cardDescription: {
        color: '#999999',
        fontSize: 13,
        lineHeight: 21,
        marginTop: 9,
    },
    cardLine: {
        height: 1,
        backgroundColor: '#393225',
        marginVertical: 20,
    },
    cardFooter: {
        color: '#D4AF37',
        fontSize: 10,
        letterSpacing: 1.5,
        fontWeight: '600',
    },
    sectionTitle: {
        color: '#888888',
        fontSize: 10,
        letterSpacing: 2,
        fontWeight: '600',
        marginTop: 35,
        marginBottom: 15,
    },
    quickAccess: {
        flexDirection: 'row',
        gap: 12,
    },
    quickCard: {
        flex: 1,
        backgroundColor: '#171717',
        borderWidth: 1,
        borderColor: '#292929',
        borderRadius: 12,
        padding: 15,
        minHeight: 120,
    },
    quickIcon: {
        color: '#D4AF37',
        fontSize: 22,
        marginBottom: 13,
    },
    quickTitle: {
        color: '#FFFFFF',
        fontSize: 13,
        fontWeight: '600',
    },
    quickSubtitle: {
        color: '#777777',
        fontSize: 10,
        marginTop: 6,
        lineHeight: 16,
    },
    exploreCard: {
        backgroundColor: '#171717',
        borderWidth: 1,
        borderColor: '#292929',
        borderRadius: 12,
        padding: 18,
        marginBottom: 12,
    },
    footer: {
        height: 55,
        borderTopWidth: 1,
        borderTopColor: '#252525',
        paddingHorizontal: 24,
        flexDirection: 'row',
        justifyContent: 'space-between',
        alignItems: 'center',
    },
    footerText: {
        color: '#777777',
        fontSize: 9,
        letterSpacing: 2,
    },
    footerVersion: {
        color: '#555555',
        fontSize: 9,
        letterSpacing: 1,
    },
});
